// Deep Research 前端逻辑：视图切换、接口调用、NDJSON 流式读取与报告渲染。
(function () {
  "use strict";

  const $ = (sel) => document.querySelector(sel);

  const state = {
    planId: null,
    question: "",
    topic: "",
    steps: [],            // 步骤快照（含 status）
    editing: false,       // 计划是否处于编辑态
    activities: {},       // 步骤下标 -> 活动文本数组
    report: "",           // 累计的报告 Markdown
    selected: null,       // 当前选中：步骤下标 或 "report"
    follow: true,         // 是否自动跟随当前执行步骤
    running: false,
    done: false,
    finalMarkdown: "",
  };

  /* ---------- 视图切换 ---------- */
  function showView(name) {
    ["view-home", "view-plan", "view-workbench"].forEach((id) => {
      $("#" + id).classList.toggle("hidden", id !== name);
    });
    window.scrollTo(0, 0);
  }

  /* ---------- 首页：能力状态与解析 ---------- */
  async function loadConfig() {
    try {
      const res = await fetch("/api/config");
      const cfg = await res.json();
      const el = $("#config-status");
      if (!cfg.model) {
        el.innerHTML = '<span class="bad">未配置 OPENAI_API_KEY / OPENAI_MODEL，请在 .env 中补全后再使用。</span>';
      } else {
        const parts = [];
        parts.push("模型已就绪" + (cfg.model_name ? " · " + cfg.model_name : ""));
        parts.push(cfg.web_search ? "联网搜索已启用" : "未配置 TAVILY_API_KEY（联网搜索不可用）");
        el.textContent = parts.join(" ｜ ");
      }
      return cfg;
    } catch (e) {
      $("#config-status").innerHTML = '<span class="bad">无法连接后端服务。</span>';
      return null;
    }
  }

  async function parseQuestion() {
    const question = $("#question-input").value.trim();
    if (!question) {
      showError("#home-error", "请输入要研究的问题。");
      return;
    }
    hideError("#home-error");
    const btn = $("#parse-btn");
    btn.disabled = true;
    btn.textContent = "正在解析…";
    try {
      const res = await post("/api/parse", { question });
      if (res.reply) {
        // coordinator 直接回复（问候 / 澄清），留在首页展示
        showError("#home-error", res.reply);
        return;
      }
      state.planId = res.plan_id;
      state.question = question;
      state.topic = res.topic || "";
      state.steps = res.steps || [];
      state.editing = false;
      state.activities = {};
      state.report = "";
      state.selected = null;
      state.done = false;
      renderPlan();
      showView("view-plan");
    } catch (e) {
      showError("#home-error", e.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "解析需求";
    }
  }

  /* ---------- 计划确认 / 编辑 ---------- */
  function stepTypeLabel(t) {
    return t === "processing" ? "计算" : "检索";
  }

  function renderPlan() {
    $("#plan-topic").textContent = state.topic || "研究计划";
    $("#plan-question").textContent = state.question;
    const ol = $("#plan-steps");
    ol.innerHTML = "";
    state.steps.forEach((step, i) => {
      const li = document.createElement("li");
      li.className = "step-card" + (state.editing ? " editing" : "");
      li.innerHTML =
        '<div class="step-index">' + (i + 1) + "</div>" +
        '<div class="step-body">' +
          '<h3>' + esc(step.title) + "</h3>" +
          '<p>' + esc(step.description) + "</p>" +
          '<div class="step-meta">' +
            '<span class="badge ' + step.step_type + '">' + stepTypeLabel(step.step_type) + "</span>" +
            (step.depends_on && step.depends_on.length
              ? '<span class="badge">依赖第 ' + step.depends_on.map((d) => d + 1).join("、") + " 步</span>"
              : "") +
          "</div>" +
        "</div>";
      if (state.editing) {
        const body = li.querySelector(".step-body");
        const titleInput = document.createElement("input");
        titleInput.type = "text";
        titleInput.value = step.title;
        titleInput.setAttribute("data-key", "title");
        const descInput = document.createElement("textarea");
        descInput.value = step.description;
        descInput.setAttribute("data-key", "description");
        body.insertBefore(descInput, body.firstChild);
        body.insertBefore(titleInput, body.firstChild);
      }
      ol.appendChild(li);
    });
    $("#edit-toggle-btn").classList.toggle("hidden", state.editing);
    $("#regenerate-btn").classList.toggle("hidden", state.editing);
    $("#back-home-btn").classList.toggle("hidden", state.editing);
    $("#start-btn").classList.toggle("hidden", state.editing);
    $("#save-plan-btn").classList.toggle("hidden", !state.editing);
    $("#cancel-edit-btn").classList.toggle("hidden", !state.editing);
  }

  function enterEdit() {
    state.editing = true;
    hideError("#plan-error");
    renderPlan();
  }

  function cancelEdit() {
    state.editing = false;
    renderPlan();
  }

  async function savePlan() {
    const cards = $("#plan-steps").querySelectorAll(".step-card");
    const steps = [];
    cards.forEach((card) => {
      const title = card.querySelector('input[data-key="title"]').value;
      const desc = card.querySelector('textarea[data-key="description"]').value;
      steps.push({ title, description: desc });
    });
    try {
      const res = await post("/api/plan/" + state.planId + "/edit", { steps });
      state.steps = res.steps || [];
      state.editing = false;
      renderPlan();
    } catch (e) {
      showError("#plan-error", e.message);
    }
  }

  async function regenerate() {
    hideError("#plan-error");
    const btn = $("#regenerate-btn");
    btn.disabled = true;
    btn.textContent = "正在重新生成…";
    try {
      const res = await post("/api/parse", { question: state.question });
      if (res.reply) {
        showError("#plan-error", res.reply);
        return;
      }
      state.planId = res.plan_id;
      state.topic = res.topic || "";
      state.steps = res.steps || [];
      state.editing = false;
      renderPlan();
    } catch (e) {
      showError("#plan-error", e.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "重新生成";
    }
  }

  /* ---------- 执行工作台 ---------- */
  function startResearch() {
    hideError("#plan-error");
    state.activities = {};
    state.report = "";
    state.selected = null;
    state.follow = true;
    state.done = false;
    state.running = true;
    state.finalMarkdown = "";
    $("#wb-title").textContent = state.topic || state.question;
    $("#download-btn").disabled = true;
    $("#report-pane").classList.add("hidden");
    $("#step-detail").classList.remove("hidden");
    renderRail();
    showStepDetail(state.steps.length ? 0 : null);
    showView("view-workbench");
    streamResearch();
  }

  async function streamResearch() {
    let res;
    try {
      res = await fetch("/api/research", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plan_id: state.planId }),
      });
    } catch (e) {
      onResearchError("无法连接后端：" + e.message);
      return;
    }
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const body = await res.json();
        detail = body.detail || body.message || detail;
      } catch (_) {}
      onResearchError(detail);
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buffer.indexOf("\n")) >= 0) {
          const line = buffer.slice(0, idx).trim();
          buffer = buffer.slice(idx + 1);
          if (line) handleEvent(JSON.parse(line));
        }
      }
    } catch (e) {
      onResearchError("读取流中断：" + e.message);
    }
  }

  function handleEvent(ev) {
    switch (ev.type) {
      case "stage":
        applySteps(ev.steps || []);
        if (state.follow && ev.index != null && ev.status === "running") {
          state.selected = ev.index;  // 自动跟随当前步骤；用户手动回看后停止跟随
        }
        renderRail();
        if (state.selected !== "report" && state.selected != null) {
          showStepDetail(state.selected);
        }
        break;
      case "activity": {
        const key = ev.index == null ? -1 : ev.index;
        if (!state.activities[key]) state.activities[key] = [];
        state.activities[key].push(ev.message);
        if (state.selected === key) showStepDetail(key);
        break;
      }
      case "report_start":
        state.report = "";
        state.selected = "report";
        showReportPane();
        break;
      case "report_delta":
        state.report += ev.text;
        renderReportDebounced();
        break;
      case "done":
        state.done = true;
        state.running = false;
        state.finalMarkdown = ev.markdown || "";
        applySteps(ev.steps || []);
        if (ev.warnings && ev.warnings.length) {
          state.warnings = ev.warnings;
        }
        renderRail();
        renderReport();
        $("#download-btn").disabled = false;
        updateFollowBtn();
        break;
      case "error":
        onResearchError(ev.message || "研究失败");
        break;
    }
  }

  function applySteps(steps) {
    if (!Array.isArray(steps) || !steps.length) return;
    // 若步骤数变化（补查/重规划），重建活动映射不丢失已有内容
    if (steps.length !== state.steps.length) {
      const merged = {};
      Object.keys(state.activities).forEach((k) => { merged[k] = state.activities[k]; });
      state.activities = merged;
    }
    state.steps = steps;
  }

  function renderRail() {
    const rail = $("#rail");
    const ul = document.createElement("ul");
    state.steps.forEach((step, i) => {
      const li = document.createElement("li");
      const status = step.status;
      li.className = (state.selected === i ? "active " : "") + (status === "running" ? "current" : "");
      li.innerHTML =
        '<span class="status-dot ' + status + '"></span>' +
        '<div class="rail-title">' + esc(step.title) + "</div>" +
        '<div class="rail-meta">' + stepTypeLabel(step.step_type) + " · " + statusLabel(status) + "</div>";
      li.addEventListener("click", () => { selectStep(i); });
      ul.appendChild(li);
    });
    // 报告条目
    const reportLi = document.createElement("li");
    reportLi.className = state.selected === "report" ? "active" : "";
    const reportRunning = state.running && !state.done && allStepsDone();
    reportLi.innerHTML =
      '<span class="status-dot ' + (state.done ? "done" : (reportRunning ? "running" : "")) + '"></span>' +
      '<div class="rail-title">生成报告</div>' +
      '<div class="rail-meta">' + (state.done ? "已完成" : (state.report ? "生成中" : "等待")) + "</div>";
    reportLi.addEventListener("click", () => { selectReport(); });
    ul.appendChild(reportLi);
    rail.innerHTML = "";
    rail.appendChild(ul);
  }

  function allStepsDone() {
    return state.steps.length > 0 && state.steps.every((s) => s.status === "done" || s.status === "incomplete");
  }

  function statusLabel(s) {
    return s === "running" ? "进行中" : s === "done" ? "已完成" : s === "incomplete" ? "有缺项" : "待执行";
  }

  function selectStep(i) {
    state.selected = i;
    state.follow = false;  // 用户手动回看，暂停自动跟随
    updateFollowBtn();
    renderRail();
    showStepDetail(i);
  }

  function selectReport() {
    state.selected = "report";
    state.follow = false;
    updateFollowBtn();
    renderRail();
    showReportPane();
  }

  function resumeFollow() {
    state.follow = true;
    const runningIdx = state.steps.findIndex((s) => s.status === "running");
    if (runningIdx >= 0) state.selected = runningIdx;
    updateFollowBtn();
    renderRail();
    if (state.selected === "report") showReportPane();
    else showStepDetail(state.selected);
  }

  function updateFollowBtn() {
    $("#follow-btn").classList.toggle("hidden", state.follow || !state.running);
  }

  function showStepDetail(i) {
    $("#report-pane").classList.add("hidden");
    $("#step-detail").classList.remove("hidden");
    const el = $("#step-detail");
    if (i == null || !state.steps[i]) {
      el.innerHTML = '<p class="empty-hint">等待开始…</p>';
      return;
    }
    const step = state.steps[i];
    const acts = state.activities[i] || [];
    let html =
      '<h3 class="detail-title">' + esc(step.title) + "</h3>" +
      '<p class="detail-desc">' + esc(step.description) + "</p>";
    if (acts.length) {
      html += '<div class="activity-log">';
      acts.forEach((m) => {
        const cls = /失败|错误|Error|不超过|上限/.test(m) ? "" : (/web_search|read_page|python_repl_tool/.test(m) ? "tool" : "");
        html += '<div class="line ' + cls + '">' + esc(m) + "</div>";
      });
      html += "</div>";
    } else if (state.steps[i].status === "running") {
      html += '<p class="empty-hint">正在执行…</p>';
    } else {
      html += '<p class="empty-hint">暂无活动记录。</p>';
    }
    el.innerHTML = html;
  }

  function showReportPane() {
    $("#step-detail").classList.add("hidden");
    $("#report-pane").classList.remove("hidden");
    renderReport();
  }

  let renderTimer = null;
  function renderReportDebounced() {
    if (renderTimer) clearTimeout(renderTimer);
    renderTimer = setTimeout(() => { renderTimer = null; renderReport(); }, 100);
  }

  function renderReport() {
    const el = $("#report-pane");
    if (!state.report && !state.finalMarkdown) {
      el.innerHTML = '<p class="empty-hint">正在生成报告…</p>';
      return;
    }
    const md = state.finalMarkdown || state.report;
    let html = '<article class="report-body">' + renderMarkdown(md) + "</article>";
    if (state.warnings && state.warnings.length && state.done) {
      html += '<div class="warnings"><strong>提示</strong><ul>' +
        state.warnings.map((w) => "<li>" + esc(w) + "</li>").join("") + "</ul></div>";
    }
    el.innerHTML = html;
  }

  function onResearchError(message) {
    state.running = false;
    state.done = false;
    const el = $("#report-pane");
    $("#report-pane").classList.remove("hidden");
    $("#step-detail").classList.add("hidden");
    el.innerHTML = '<div class="warnings"><strong>本次研究未完成</strong><p>' + esc(message) +
      '</p><p>可点击「新研究」或返回修改问题后重试。</p></div>';
  }

  function downloadReport() {
    if (!state.finalMarkdown) return;
    const blob = new Blob([state.finalMarkdown], { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "report.md";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(a.href);
  }

  /* ---------- 工具函数 ---------- */
  async function post(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const data = await res.json();
        detail = data.detail || data.message || detail;
      } catch (_) {}
      throw new Error(detail);
    }
    return res.json();
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function showError(sel, msg) {
    const el = $(sel);
    el.textContent = msg;
    el.classList.remove("hidden");
  }
  function hideError(sel) {
    $(sel).classList.add("hidden");
  }

  /* ---------- 极简 Markdown 渲染（禁用原始 HTML） ---------- */
  function renderMarkdown(md) {
    const text = String(md == null ? "" : md).replace(/\r\n?/g, "\n");
    // 1. 抽取围栏代码块，用占位符保护
    const codeBlocks = [];
    const noCode = text.replace(/```[^\n]*\n?([\s\S]*?)```/g, function (_, code) {
      codeBlocks.push("<pre><code>" + esc(code.replace(/\n$/, "")) + "</code></pre>");
      return "\n@@CODE" + (codeBlocks.length - 1) + "@@\n";
    });

    const lines = noCode.split("\n");
    const out = [];
    let listType = null;
    let inParagraph = [];
    let tableRows = null;

    function flushParagraph() {
      if (inParagraph.length) {
        out.push("<p>" + inline(inParagraph.join(" ")) + "</p>");
        inParagraph = [];
      }
    }
    function flushList() { listType = null; }
    function flushTable() {
      if (tableRows && tableRows.length) {
        let html = "<table>";
        tableRows.forEach((row, r) => {
          const tag = r === 0 ? "th" : "td";
          html += "<tr>" + row.map((c) => "<" + tag + ">" + inline(c.trim()) + "</" + tag + ">").join("") + "</tr>";
        });
        html += "</table>";
        out.push(html);
        tableRows = null;
      }
    }

    for (let i = 0; i < lines.length; i++) {
      let line = lines[i];
      const codeMatch = line.match(/^@@CODE(\d+)@@$/);
      if (codeMatch) {
        flushParagraph(); flushList(); flushTable();
        out.push(codeBlocks[Number(codeMatch[1])]);
        continue;
      }
      // 表格
      if (/^\s*\|.*\|\s*$/.test(line) && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1] || "")) {
        flushParagraph(); flushList();
        if (!tableRows) tableRows = [];
        tableRows.push(splitTableRow(line));
        continue;
      }
      if (/^\s*\|?[\s:|-]+\|?\s*$/.test(line) && tableRows && tableRows.length === 1) {
        // 分隔行：跳过
        continue;
      }
      // 标题
      const h = line.match(/^(#{1,6})\s+(.*)$/);
      if (h) {
        flushParagraph(); flushList(); flushTable();
        const level = h[1].length;
        out.push("<h" + level + ">" + inline(h[2]) + "</h" + level + ">");
        continue;
      }
      // 水平线
      if (/^\s*(---+|\*\*\*+|___+)\s*$/.test(line)) {
        flushParagraph(); flushList(); flushTable();
        out.push("<hr>");
        continue;
      }
      // 引用
      if (/^\s*>\s?/.test(line)) {
        flushParagraph(); flushList(); flushTable();
        out.push("<blockquote>" + inline(line.replace(/^\s*>\s?/, "")) + "</blockquote>");
        continue;
      }
      // 无序列表
      const ul = line.match(/^\s*[-*+]\s+(.*)$/);
      if (ul) {
        flushParagraph(); flushTable();
        if (listType !== "ul") { if (listType) flushList(); out.push("<ul>"); listType = "ul"; }
        out.push("<li>" + inline(ul[1]) + "</li>");
        continue;
      }
      // 有序列表
      const ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
      if (ol) {
        flushParagraph(); flushTable();
        if (listType !== "ol") { if (listType) flushList(); out.push("<ol>"); listType = "ol"; }
        out.push("<li>" + inline(ol[1]) + "</li>");
        continue;
      }
      // 空行
      if (/^\s*$/.test(line)) {
        flushParagraph(); flushList(); flushTable();
        continue;
      }
      // 普通段落
      inParagraph.push(line.trim());
    }
    flushParagraph(); flushList(); flushTable();
    return out.join("\n");
  }

  function splitTableRow(line) {
    return line.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|").map((c) => c.trim());
  }

  function inline(s) {
    let t = esc(s);
    // 行内代码（先处理，避免与其它符号冲突）
    t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
    // 链接 [text](url)，仅允许 http/https
    t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    // 加粗与斜体
    t = t.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/(^|[^*])\*([^*]+)\*(?!\*)/g, "$1<em>$2</em>");
    return t;
  }

  /* ---------- 事件绑定 ---------- */
  function bind() {
    $("#parse-btn").addEventListener("click", parseQuestion);
    $("#question-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) parseQuestion();
    });
    $("#edit-toggle-btn").addEventListener("click", enterEdit);
    $("#cancel-edit-btn").addEventListener("click", cancelEdit);
    $("#save-plan-btn").addEventListener("click", savePlan);
    $("#regenerate-btn").addEventListener("click", regenerate);
    $("#back-home-btn").addEventListener("click", () => showView("view-home"));
    $("#start-btn").addEventListener("click", startResearch);
    $("#follow-btn").addEventListener("click", resumeFollow);
    $("#new-btn").addEventListener("click", () => { state.done = false; showView("view-home"); });
    $("#download-btn").addEventListener("click", downloadReport);
  }

  document.addEventListener("DOMContentLoaded", () => {
    bind();
    loadConfig();
  });
})();
