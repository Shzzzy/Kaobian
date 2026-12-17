<template>
  <OnboardingWizard v-if="needsOnboarding" @completed="finishOnboarding" />
  <div v-else class="wb">
    <aside class="sidebar">
      <div class="brand"><span class="sun"></span><b>备考日程</b></div>
      <nav>
        <button :class="{ on: view === 'today' }" @click="view = 'today'"><Clock />今天</button>
        <button :class="{ on: view === 'flow' }" @click="view = 'flow'"><Guide />学习流程</button>
        <button :class="{ on: view === 'calendar' }" @click="view = 'calendar'"><Calendar />日历</button>
        <button :class="{ on: view === 'study' }" @click="view = 'study'"><Reading />学习资料</button>
        <button :class="{ on: view === 'jobs' }" @click="view = 'jobs'"><Briefcase />招考岗位</button>
        <button @click="startFocus(selectedTask)"><Aim />专注</button>
      </nav>
      <p class="side-label">每日流程</p>
      <button class="sub" @click="view = 'today'">今日安排</button>
      <button class="sub" @click="view = 'calendar'">日终复盘</button>
      <p class="side-label">每周流程</p>
      <button class="sub" @click="view = 'calendar'">周计划</button>
      <button class="sub" @click="view = 'calendar'">周复盘</button>
      <div class="side-bottom"><span class="ok-dot"></span><span>本地数据<br>已连接</span></div>
    </aside>

    <section class="workspace">
      <header class="toolbar">
        <div class="tools">
          <button @click="moveDay(-1)"><ArrowLeft /></button>
          <button @click="moveDay(1)"><ArrowRight /></button>
          <button class="today-btn" @click="goToday">今天</button>
          <span class="countdown" v-for="e in countdownExams" :key="e.id"><i></i>{{ shortName(e.name) }} {{ daysTo(e.exam_date) }}天</span>
        </div>
        <div class="tools right"><span class="muted">{{ selectedDate }}</span><button @click="view='settings'"><Setting /></button><span class="avatar">备</span></div>
      </header>

      <!-- 今天 -->
      <div v-if="view === 'today'" class="today-view">
        <aside class="objectives">
          <p class="kicker">THIS WEEK / 本周目标</p>
          <div class="between"><b>本周学习时间</b><strong>{{ (weekMinutes / 60).toFixed(1) }} / {{ profile?.weekly_target_hours || 9 }}h</strong></div>
          <div class="progress"><span :style="{ width: weekPercent + '%' }"></span></div>
          <div class="goal" v-for="s in subjects.slice(0, 4)" :key="s.id">
            <span class="dot" :style="{ background: subjectColor(s.sort_order) }"></span>
            <div><b>{{ s.name }}</b><small>{{ knowledgeBySubject(s.id).length }} 个知识点</small></div>
          </div>
          <div class="suggestion">
            <b><i></i>今日调整建议</b>
            <p>{{ suggestionText }}</p>
            <button @click="showSuggestion = !showSuggestion">查看依据与方案</button>
            <small v-if="showSuggestion">{{ suggestionBasis }}</small>
          </div>
        </aside>

        <main class="today-col">
          <h1>{{ weekdayName(selectedDate) }}</h1>
          <p class="date-sub">{{ formatDate(selectedDate) }} · {{ dashboard?.phase?.name || '正在读取阶段' }}</p>
          <div class="day-progress"><div><span :style="{ width: donePercent + '%' }"></span></div><small>{{ doneCount }} / {{ tasks.length }} 已完成 · {{ totalMinutes }} 分钟</small></div>
          <button class="quick-add" @click="quickAdd"><Plus />添加任务</button>
          <button v-if="tasks.length" class="checkin-trigger" @click="startTodayLearning">{{ focus.totalSeconds > 0 ? '今日学习进行中 · 继续学习' : '开始今日学习' }}</button>
          <div v-if="focus.totalSeconds > 0" class="session-bar"><div><b>今日学习 {{ clock(focus.totalSeconds) }}</b><small>当前：{{ activeSessionTask?.title || '未选择任务' }} · {{ focus.running ? '秒表中' : '已暂停' }}</small></div><button @click="focus.open=true">继续学习</button><button @click="finishSessionForCheckin">结束今日学习</button></div>
          <div v-if="!tasks.length" class="empty">
            <Calendar /><h3>这一天还没有安排</h3><p>根据当前阶段、可用时间和学习记录生成今天的安排。</p>
            <button class="primary" @click="generateToday">生成学习方案</button>
          </div>
          <template v-else>
            <p class="group-title">接下来</p>
            <article v-for="t in activeTasks" :key="t.id" class="task" :class="{ selected: selectedTask?.id === t.id }">
              <div class="task-row" @click="selectedId = t.id">
                <button class="check" @click.stop="toggleTask(t)"><Check /></button>
                <div><b>{{ t.title }}</b><span v-if="selectedTask?.id === t.id" class="state">{{ taskLabel(t) }}</span><small>{{ t.module || '综合' }} · {{ resourceFor(t) ? `${resourceFor(t).name}${hasAcquisition(resourceFor(t)) ? '' : '（缺少获取方式）'}` : '缺少学习资料及获取方式' }}</small></div>
                <em>{{ t.planned_minutes }} 分钟</em>
              </div>
              <div v-if="selectedTask?.id === t.id" class="detail">
                <p>完成任务后会把实际学习时长写入学习记录，并更新当天进度。</p>
                <div class="resource"><Document /><span>{{ resourceFor(t) ? (hasAcquisition(resourceFor(t)) ? `${resourceFor(t).name} · ${resourceWhere(resourceFor(t))}` : `${resourceFor(t).name} · 还没有填写获取方式`) : '这个知识点还没有学习资料和获取来源' }}</span><button @click="openResource(t)">{{ resourceFor(t) && hasAcquisition(resourceFor(t)) ? '查看怎么获取' : '添加资料' }}</button></div>
                <div class="between"><button class="link" @click="showTaskReason = !showTaskReason">为什么这样安排</button><button class="go" @click="startFocus(t)"><VideoPlay />开始学习 · 预计 {{ t.planned_minutes }} 分钟</button></div>
                <ul v-if="showTaskReason"><li v-for="r in taskReasons(t)" :key="r">{{ r }}</li></ul>
              </div>
            </article>
            <template v-if="doneTasks.length"><p class="group-title">已完成</p>
              <article v-for="t in doneTasks" :key="t.id" class="task done"><div class="task-row" @click="selectedId = t.id"><button class="check" @click.stop="toggleTask(t)"><Check /></button><div><b>{{ t.title }}</b><small>{{ t.module || '综合' }}</small></div><em>{{ t.planned_minutes }} 分钟</em></div></article>
            </template>
          </template>
        </main>

        <aside class="schedule">
          <div class="schedule-head between"><b>当日时间轴</b><span>19:00 — 21:30</span></div>
          <div class="timeline">
            <div v-for="m in [0,30,60,90,120,150]" :key="m" class="line" :style="{ top: m * 2.6 + 'px' }"><span>{{ clock(19*60+m) }}</span></div>
            <button v-for="(t,i) in activeTasks" :key="t.id" class="event" :class="['tone-'+i%3,{sel:selectedTask?.id===t.id}]" :style="eventStyle(i)" @click="selectedId=t.id"><b>{{ t.title }}</b><small>{{ taskStart(i) }} · {{ t.planned_minutes }} 分钟</small></button>
          </div>
          <div class="upcoming"><strong>{{ nextExam ? daysTo(nextExam.exam_date) : '—' }}</strong><div><small>下一考试目标 · {{ nextExam?.date_is_estimate ? '预计' : '官方' }}</small><b>{{ nextExam?.name || '尚未设置' }}</b><a v-if="nextExam?.official_url" :href="nextExam.official_url" target="_blank">打开官方入口 ↗</a></div></div>
        </aside>
      </div>

      <!-- 日历 -->
      <div v-else-if="view === 'flow'" class="flow-view">
        <main class="flow-main">
          <header class="flow-head"><div><p class="kicker">LEARNING FLOW / 总学习流程</p><h1>从确定目标到下一轮调整</h1><p>系统根据真实数据判断你当前走到了哪一步，并只突出下一步最重要的动作。</p></div><div class="flow-total"><strong>{{ flowProgress }}%</strong><span>流程完成度</span><div><i :style="{width:flowProgress+'%'}"></i></div></div></header>
          <section class="flow-track">
            <button v-for="(s,i) in workflowSteps" :key="s.id" class="flow-step" :class="s.status" @click="runFlowAction(s)">
              <span class="flow-no"><Check v-if="s.status==='done'"/><template v-else>{{ s.no }}</template></span>
              <div><small>{{ s.status==='done' ? '已完成' : s.status==='current' ? '当前下一步' : '后续步骤' }}</small><h3>{{ s.title }}</h3><p>{{ s.desc }}</p><em>{{ s.metric }}</em></div>
              <span v-if="i<workflowSteps.length-1" class="flow-connector"></span>
            </button>
          </section>
          <section class="parallel-track"><div><p class="kicker">PARALLEL TRACK / 并行主线</p><h2>招考信息与岗位</h2></div><div class="parallel-steps"><button @click="view='jobs'"><i><Check /></i><span><b>官方入口已整理</b><small>{{ sources.length }} 个官方来源 · 核对日 {{ today }}</small></span></button><button @click="view='jobs'"><i :class="{pending:!positions.length}">{{ positions.length ? '✓' : '2' }}</i><span><b>{{ positions.length ? '职位表已导入' : '等待导入职位表' }}</b><small>{{ positions.length ? `已入库 ${positions.length} 个岗位` : '从官方公告下载后导入筛选' }}</small></span></button></div></section>
        </main>
        <aside class="flow-side"><section class="next-card"><p class="kicker">当前下一步</p><h2>{{ currentWorkflowStep?.title }}</h2><p>{{ currentWorkflowStep?.desc }}</p><div class="next-evidence"><b>为什么显示这一步</b><span>{{ currentWorkflowStep?.metric }}</span></div><button class="primary" @click="runFlowAction(currentWorkflowStep)">{{ flowActionLabel(currentWorkflowStep?.action) }} →</button></section>
          <section class="evidence-card"><p class="kicker">当前数据依据</p><div><span>考试目标</span><b>{{ exams.length }}</b></div><div><span>已配置学习阶段</span><b>{{ phases.length }}</b></div><div><span>已登记获取方式资料</span><b>{{ validResources.length }}</b></div><div><span>今日真实学习记录</span><b>{{ todayRecords.length }}</b></div><div><span>当前待复习错题</span><b>{{ dashboard?.due_reviews?.length || 0 }}</b></div><div><span>已导入岗位</span><b>{{ positions.length }}</b></div></section>
        </aside>
      </div>

      <!-- 日历 -->
      <div v-else-if="view === 'calendar'" class="calendar-view">
        <aside class="sub-side">
          <p class="kicker">CALENDAR / 完整日历</p><h2>考试与学习</h2><p>学习任务、阶段复盘和招考节点放在同一张日历里。</p>
          <span class="filter on">全部安排</span><span class="filter">考试目标</span><span class="filter">学习任务</span>
        </aside>
        <main class="month">
          <div class="month-head between"><h2>{{ calendarTitle }}</h2><div><button @click="calendarMonth = addMonth(calendarMonth,-1)">‹</button><button @click="calendarMonth = today.slice(0,7)">今天</button><button @click="calendarMonth = addMonth(calendarMonth,1)">›</button></div></div>
          <div class="week-head"><span v-for="d in ['一','二','三','四','五','六','日']" :key="d">{{ d }}</span></div>
          <div class="month-grid"><button v-for="d in monthDays" :key="d.key" class="day" :class="{ muted:!d.inMonth, today:d.key===today, selected:d.key===calendarSelected }" @click="d.inMonth && (calendarSelected=d.key)"><strong>{{ d.day }}</strong><span v-for="e in eventsOn(d.key).slice(0,2)" :key="e.title" :class="e.kind">{{ e.title }}</span></button></div>
        </main>
        <aside class="calendar-detail"><p class="kicker">{{ calendarSelected }}</p><h2>{{ selectedCalendarEvents[0]?.title || '当天暂无安排' }}</h2><p>点击日历中的日期查看当天学习任务和考试节点。官方节点与预计日期会明确区分。</p><div class="facts"><div v-for="e in selectedCalendarEvents" :key="e.title"><span>{{ e.kind === 'exam' ? '考试目标' : '学习任务' }}</span><b>{{ e.title }}</b></div></div><button class="primary" @click="goToday">回到今天的安排</button></aside>
      </div>

      <!-- 学习资料 -->
      <div v-else-if="view === 'study'" class="study-view">
        <aside class="sub-side"><p class="kicker">STUDY / 知识点在哪里学</p><h2>学习内容</h2><p>选择科目后，直接查看可以去哪里学习这些知识和获取相关资料。</p><button v-for="s in subjects" :key="s.id" class="subject" :class="{on:studySubject?.id===s.id}" @click="changeSubject(s.id)"><span>{{ s.name }}</span><small>{{ s.category }}</small></button></aside>
        <main class="study-main"><header><div><h2>{{ studySubject?.name || '当前学习内容' }} · {{ dashboard?.phase?.name || '阶段' }}</h2><p>{{ dashboard?.phase?.goal || '请先在备考档案中设置阶段目标。' }}</p></div><b>{{ phasePercent }}%</b></header>
          <div class="method-flow"><div v-for="step in methodSteps" :key="step.no"><i>{{ step.no }}</i><b>{{ step.title }}</b><span>{{ step.desc }}</span><small>{{ step.output }}</small></div></div>
          <div class="between"><p class="group-title">{{ studySubject?.name || '当前科目' }} · 推荐学习渠道 · {{ knowledgeLinkItems.length }} 个</p><button class="refresh-links" :disabled="refreshingLinks" @click="refreshKnowledgeLinks">{{ refreshingLinks ? '刷新中…' : '刷新推荐' }}</button></div>
          <div class="knowledge-links"><a v-for="item in knowledgeLinkItems" :key="item.url" :href="item.url" target="_blank" rel="noreferrer"><span class="link-badges"><span class="link-kind">{{ item.kind }}</span><span class="cost" :class="{paid:!item.is_free}">{{ item.cost_label }}</span><span class="reliability" :class="item.reliability">{{ item.reliability_label }}</span></span><div><b>{{ item.name }}</b><p>{{ item.description }}</p><small>{{ item.provider }} · {{ item.search_hint }}</small><small>来源核对：{{ item.last_verified || today }}</small></div><em>打开 ↗</em></a></div>
          <template v-if="resourcesForSubject.length"><div class="between"><p class="group-title">我正在使用的资料 · {{ resourcesForSubject.length }} 份</p><button class="link" @click="openMaterialDialog()">＋ 补充资料</button></div><button v-for="r in resourcesForSubject" :key="r.id" class="resource-row" :class="{selected:selectedMaterial?.id===r.id}" @click="selectedMaterialId=r.id"><Document /><span><b>{{ r.name }}</b><small>{{ hasAcquisition(r) ? `获取：${resourceWhere(r)}` : '缺少获取方式' }}</small></span><em :class="{warn:validity(r)!=='当前可用'||!hasAcquisition(r)}">{{ hasAcquisition(r) ? validity(r) : '待填写来源' }}</em></button></template>
        </main>
        <aside class="material-detail"><template v-if="selectedMaterial"><p class="kicker">我正在使用的资料</p><h2>{{ selectedMaterial.name }}</h2><p>{{ selectedMaterial.material_type || '学习资料' }} · {{ selectedMaterial.version || selectedMaterial.year || '版本未填写' }} · {{ selectedMaterial.subject || studySubject?.name || '科目未填写' }}</p>
          <div class="validity acquisition"><b>从哪里获得</b><p v-if="selectedMaterial.access_url || selectedMaterial.acquisition_note">{{ selectedMaterial.acquisition_note || accessLabel(selectedMaterial.access_type) }}</p><p v-else>这份资料还没有填写获取入口或获取步骤，目前只能看见名称，不能算作可执行推荐。</p><dl><dt>获取方式</dt><dd>{{ accessLabel(selectedMaterial.access_type) }}</dd><dt>发布/提供方</dt><dd>{{ selectedMaterial.source || '未填写' }}</dd><dt>适用考试</dt><dd>{{ selectedMaterial.applicable_exam || '未填写' }}</dd><dt>时效状态</dt><dd>{{ validity(selectedMaterial) }}</dd><dt>核对时间</dt><dd>{{ selectedMaterial.verified_at || '未核对' }}</dd></dl><a v-if="selectedMaterial.access_url" class="primary linkbtn" :href="selectedMaterial.access_url" target="_blank" rel="noreferrer">打开获取入口 ↗</a></div>
          <button class="secondary" @click="openMaterialDialog(selectedMaterial)">编辑资料与获取方式</button></template>
          <template v-else><p class="kicker">当前科目 · 去哪里学</p><h2>{{ studySubject?.name || '选择科目' }}</h2><p>左侧列表是已经核对过的官方或公开平台入口。打开后可按页面提示查找考试大纲、基础课程或权威知识。</p><div class="validity"><b>入口说明</b><dl><dt>官方大纲</dt><dd>先确认考试范围和题型要求</dd><dt>公开课程</dt><dd>用于理解基础知识，不等于押题</dd><dt>时政法律</dt><dd>只使用权威、当前有效的来源</dd></dl></div><p class="link-safe">第三方平台只提供主页和检索方向，不虚构具体课程链接；涉及报名和考试范围时，以官方公告为准。</p></template></aside>
      </div>

      <!-- 招考岗位 -->
      <div v-else-if="view === 'jobs'" class="jobs-view">
        <aside class="sub-side"><p class="kicker">RECRUITMENT / 招考与岗位</p><h2>官方入口</h2><p>只展示经人工核对的官方网站。</p><a v-for="s in sources" :key="s.url" class="source" :href="s.url" target="_blank"><i></i><span><b>{{ s.name }}</b><small>{{ s.category }} · {{ s.note }}</small></span></a></aside>
        <main class="jobs-main"><header><div><h2>招考与岗位</h2><p>导入官方职位表后，根据学历、专业、政治面貌和基层经历进行初步筛选。</p></div><span>来源核对日：{{ today }}</span></header>
          <div class="import"><div><b>导入官方职位表</b><p>支持 .xlsx / .xlsm / .csv，保留原始岗位字段，不编造岗位。</p></div><input ref="fileInput" type="file" accept=".xlsx,.xlsm,.csv" @change="importPositions" /><button class="primary" @click="fileInput?.click()">{{ importing ? '正在导入…' : '选择文件并导入' }}</button></div>
          <div class="between"><p class="group-title">我的岗位 · {{ filteredPositions.length }} 条</p><span class="muted">条件来自个人档案：{{ profile?.education }} / {{ profile?.major_category || '专业未填' }}</span></div>
          <div v-if="positions.length" class="job-table"><div class="job-head"><span>单位与岗位</span><span>专业</span><span>学历</span><span>判断</span></div><button v-for="p in filteredPositions" :key="p.id" :class="{on:selectedPosition?.id===p.id}" @click="selectedPosition=p"><span><b>{{ p.position_name }}</b><small>{{ p.unit_name }} · {{ p.position_code || '无代码' }}</small></span><span>{{ p.major || '不限' }}</span><span>{{ p.education || '未写' }}</span><em :class="{maybe:matchPosition(p)!=='明确符合'}">{{ matchPosition(p) }}</em></button></div>
          <div v-else class="empty"><Briefcase /><h3>还没有导入职位表</h3><p>请先从左侧打开官方入口，下载当年职位表，再导入这里筛选。</p></div>
        </main>
        <aside class="job-detail"><p class="kicker">当前岗位</p><h2>{{ selectedPosition?.position_name || '请选择岗位' }}</h2><p>{{ selectedPosition?.unit_name || '导入官方职位表后，这里会显示岗位条件与匹配说明。' }}</p><div class="validity"><b>匹配说明</b><p>{{ selectedPosition ? matchExplanation(selectedPosition) : '系统只做条件对照，不替代招录单位资格审核。' }}</p><dl><dt>学历</dt><dd>{{ selectedPosition?.education || '—' }}</dd><dt>专业</dt><dd>{{ selectedPosition?.major || '—' }}</dd><dt>政治面貌</dt><dd>{{ selectedPosition?.political_status || '—' }}</dd><dt>基层经历</dt><dd>{{ selectedPosition?.experience || '以官方认定为准' }}</dd><dt>来源</dt><dd>{{ selectedPosition?.source_name || '—' }}</dd></dl></div><a v-if="selectedPosition?.source_url" :href="selectedPosition.source_url" target="_blank" class="primary linkbtn">打开官方原文 ↗</a></aside>
      </div>

      <!-- 设置入口 -->
      <div v-else class="settings-fallback"><Setting /><h2>继续完成设置与 AI 配置</h2><p>这里承接旧版系统设置，下一步会继续合并。</p><button class="primary" @click="view='today'">返回今天</button></div>
    </section>

    <div v-if="focus.open" class="focus">
      <div class="between"><b>今日学习 · 秒表</b><button @click="closeFocus">返回时间轴</button></div>
      <div class="focus-center"><h2>{{ activeSessionTask?.title || '选择一项任务' }}</h2><p>{{ activeSessionTask?.module || '今日学习' }}</p><button class="ring" :style="{'--p':focusProgress+'%'}" @click="toggleSessionPause"><span>{{ clock(focus.totalSeconds) }}<small>{{ focus.running ? '秒表计时中' : '已暂停' }}</small></span></button><small>暂停时间不计入；可在下方切换任务，结束时统一确认入库</small><div class="session-tasks"><button v-for="t in activeTasks" :key="t.id" :class="{on:focus.activeTaskId===t.id}" @click="focus.activeTaskId=t.id"><span>{{ t.title }}</span><b>{{ clock(focus.taskSeconds[t.id] || 0) }}</b></button></div></div>
      <div class="focus-actions"><button @click="closeFocus">返回时间轴</button><button class="primary" @click="finishSessionForCheckin">结束今日学习</button></div>
    </div>

    <div v-if="materialDialog" class="modal-mask" @click.self="materialDialog=false">
      <form class="material-modal" @submit.prevent="saveMaterial">
        <div class="between"><h2>{{ materialForm.id ? '编辑资料与获取方式' : '添加学习资料' }}</h2><button type="button" class="close" @click="materialDialog=false">×</button></div>
        <p>这里不是普通资料清单：必须说明需要什么，以及用户从哪里获得。</p>
        <label>资料名称<input v-model="materialForm.name" required placeholder="例如：资料分析基础方法讲义" /></label>
        <div class="form-grid"><label>科目<select v-model="materialForm.subject"><option v-for="s in subjects" :key="s.id" :value="s.name">{{ s.name }}</option></select></label><label>资料类型<select v-model="materialForm.material_type"><option value="讲义">讲义</option><option value="教材">教材</option><option value="课程">课程</option><option value="题库">题库</option><option value="真题">真题</option></select></label></div>
        <div class="form-grid"><label>获取方式<select v-model="materialForm.access_type"><option value="official_site">官方网站</option><option value="course_platform">正版课程平台</option><option value="publisher">出版社或官方教材</option><option value="bookstore">正规书店</option><option value="local_file">已经保存在本地</option><option value="offline">线下资料</option><option value="recommended">他人推荐，待核对</option></select></label><label>获取入口网址<input v-model="materialForm.access_url" type="url" placeholder="购买、领取或下载页面" /></label></div>
        <label>从哪里获得、具体怎么拿<textarea v-model="materialForm.acquisition_note" rows="3" placeholder="例如：在官方课程平台购买后进入课程目录第 3 章；或资料已保存到本地 D:\\备考\\资料分析"></textarea></label>
        <div class="form-grid"><label>发布/提供方<input v-model="materialForm.source" placeholder="出版社、机构或官方单位" /></label><label>适用考试<input v-model="materialForm.applicable_exam" placeholder="例如：2027—2028 福建省考/事业编" /></label></div>
        <div class="form-grid"><label>版本或年份<input v-model="materialForm.version" placeholder="例如：2026 版" /></label><label>时效状态<select v-model="materialForm.validity_status"><option value="unverified">未核对</option><option value="current">当前可用</option><option value="review">需要结合新大纲复核</option><option value="expired">已过期或已被替代</option></select></label></div>
        <label>核对日期<input v-model="materialForm.verified_at" type="date" /></label>
        <div class="modal-actions"><button type="button" @click="materialDialog=false">取消</button><button class="primary" type="submit" :disabled="savingMaterial">{{ savingMaterial ? '正在保存…' : '保存资料' }}</button></div>
      </form>
    </div>

    <div v-if="checkin.open" class="modal-mask" @click.self="checkin.open=false">
      <div class="checkin-modal">
        <div class="between"><h2>学习助手 · 今日整理</h2><button class="close" @click="checkin.open=false">×</button></div>
        <template v-if="checkin.stage==='input'">
          <p>先选择今天的完成情况，可以用自己的话说实际学了多少、做了多少题，助手会先整理给你确认，不会直接写入。</p>
          <div class="checkin-status"><button v-for="s in checkinOptions" :key="s.value" :class="{on:checkin.status===s.value}" @click="checkin.status=s.value"><b>{{ s.label }}</b><small>{{ s.desc }}</small></button></div>
          <textarea v-model="checkin.text" rows="4" placeholder="例如：增长率的课听了一半，资料分析做了20道错6道，一共学了40分钟"></textarea>
          <div class="modal-actions"><button @click="checkin.open=false">取消</button><button class="primary" :disabled="checkin.loading" @click="previewCheckin">{{ checkin.loading ? '正在整理…' : '让助手整理' }}</button></div>
        </template>
        <template v-else-if="checkin.stage==='report'">
          <p class="checkin-lead">请确认下面这些内容是否准确，确认后才会保存到本地学习记录。</p>
          <div class="checkin-summary"><b>{{ checkin.proposal?.summary }}</b><div><span>计划任务</span><strong>{{ checkin.proposal?.planned_count }} 项</strong></div><div><span>当前已完成</span><strong>{{ checkin.proposal?.done_count }} 项</strong></div><div><span>本次确认后追加</span><strong>{{ checkin.proposal?.proposal.extra_minutes || 0 }} 分钟 · {{ checkin.proposal?.proposal.add_exercises || 0 }} 题</strong></div><div v-if="checkin.proposal?.proposal.weak_points?.length"><span>识别到的薄弱点</span><strong>{{ checkin.proposal.proposal.weak_points.join('、') }}</strong></div></div>
          <div class="modal-actions"><button @click="checkin.stage='input'">返回修改</button><button class="primary" :disabled="checkin.loading" @click="confirmCheckin">{{ checkin.loading ? '正在保存…' : '确认并保存' }}</button></div>
        </template>
        <template v-else>
          <p class="checkin-lead">今天的结果已经保存。根据真实学习情况，助手整理了 {{ checkin.nextDate }} 的安排，确认后才会写入明日时间轴。</p>
          <div class="plan-preview"><article v-for="b in checkin.plan?.blocks || []" :key="b.title"><i></i><div><b>{{ b.title }}</b><small>{{ b.module || '综合' }} · {{ b.minutes }} 分钟 · {{ b.tag || 'normal' }}</small><p v-if="b.reason">{{ b.reason }}</p></div></article></div>
          <div class="plan-reasons"><b>为什么这样调整</b><ul><li v-for="r in checkin.plan?.reasons || []" :key="r">{{ r }}</li></ul></div>
          <div class="modal-actions"><button @click="checkin.open=false">暂不采用</button><button class="primary" :disabled="checkin.loading" @click="applyNextPlan">{{ checkin.loading ? '正在应用…' : '采用明日方案' }}</button></div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
// 正式工作台：全部学习记录、任务、资料和岗位均来自本地后端。
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import OnboardingWizard from './OnboardingWizard.vue'
import { Clock, Calendar, Reading, Briefcase, Aim, ArrowLeft, ArrowRight, Setting, Plus, Check, Document, VideoPlay, Guide } from '@element-plus/icons-vue'
import { api } from '../api'

const router = useRouter()
const needsOnboarding = ref(true)
const today = dayjs().format('YYYY-MM-DD')
const view = ref('today'), selectedDate = ref(today), calendarMonth = ref(today.slice(0, 7))
const calendarSelected = ref(today), selectedId = ref<number | null>(null), studySubjectId = ref<number | null>(null), studyPointId = ref<number | null>(null), selectedPositionId = ref<number | null>(null)
const selectedMaterialId = ref<number | null>(null), materialDialog = ref(false), savingMaterial = ref(false)
const materialForm = ref<any>({})
const refreshingLinks = ref(false)
const checkin = ref<any>({open:false,stage:'input',status:'done',text:'',loading:false,proposal:null,plan:null,nextDate:''})
const checkinOptions = [
  {value:'done',label:'按计划完成',desc:'剩余未勾选任务全部完成'},
  {value:'partial',label:'部分完成',desc:'已完成一部分，保留未完成状态'},
  {value:'skip',label:'今天没有完成',desc:'如实记录当天受限或未学习'}
]
const methodSteps = [
  { no: '01', title: '确认范围', desc: '先看官方大纲和公告', output: '产出：考试范围与题型清单' },
  { no: '02', title: '学基础方法', desc: '选一种课程或教材', output: '产出：方法笔记与例题' },
  { no: '03', title: '当堂练习', desc: '学完立即做基础题', output: '产出：正确率与实际用时' },
  { no: '04', title: '错题归因', desc: '记录错因并安排复习', output: '产出：下一次复习日期' },
  { no: '05', title: '限时迁移', desc: '专项或整卷限时训练', output: '产出：下一轮补强重点' }
]
const source = ref(''), importing = ref(false), fileInput = ref<HTMLInputElement>()
const tasks = ref<any[]>([]), monthTasks = ref<any[]>([]), exams = ref<any[]>([]), profile = ref<any>(null), phases = ref<any[]>([]), resources = ref<any[]>([]), subjects = ref<any[]>([]), points = ref<any[]>([]), positions = ref<any[]>([]), sources = ref<any[]>([]), knowledgeLinkItems = ref<any[]>([]), dashboard = ref<any>(null), todayRecords = ref<any[]>([])
const showSuggestion = ref(false), showTaskReason = ref(false)
const focus = ref<any>({ open: false, running: false, totalSeconds: 0, taskSeconds: {} as Record<number, number>, activeTaskId: null as number | null, id: null as any })

async function load() {
  const monthStart = calendarMonth.value + '-01'
  const monthEnd = dayjs(monthStart).endOf('month').format('YYYY-MM-DD')
  const [dash, pTasks, mTasks, ex, prof, ph, res, subj, pts, src, recs] = await Promise.all([
    api.plan.dashboard(selectedDate.value), api.plan.tasks({ start: selectedDate.value, end: selectedDate.value }),
    api.plan.tasks({ start: monthStart, end: monthEnd }), api.profile.exams(), api.profile.get(), api.plan.phases(), api.resources.list(), api.knowledge.subjects(), api.knowledge.points(), api.recruitment.sources(), api.records.list({start:selectedDate.value,end:selectedDate.value})
  ])
  dashboard.value = dash; tasks.value = pTasks; monthTasks.value = mTasks; exams.value = ex; profile.value = prof; phases.value = ph; resources.value = res; subjects.value = subj; points.value = pts; sources.value = src; todayRecords.value = recs
  try { positions.value = await api.recruitment.positions() } catch { positions.value = [] }
  if (!selectedId.value || !tasks.value.some(t => t.id === selectedId.value)) selectedId.value = tasks.value.find(t => t.status !== 'done')?.id || tasks.value[0]?.id || null
  if (!studySubjectId.value) studySubjectId.value = subjects.value[0]?.id || null
  knowledgeLinkItems.value = await api.resources.knowledgeLinks(studySubject.value?.name || '')
  const sp = points.value.filter(p => p.subject_id === studySubjectId.value)
  if (!studyPointId.value || !sp.some(p => p.id === studyPointId.value)) studyPointId.value = sp[0]?.id || null
  if (!selectedPositionId.value && positions.value[0]) selectedPositionId.value = positions.value[0].id
  if (!selectedMaterialId.value || !resources.value.some(r => r.id === selectedMaterialId.value)) selectedMaterialId.value = resources.value.find(r => r.subject === studySubject.value?.name)?.id || resources.value[0]?.id || null
}
async function reload() { try { await load() } catch { /* 接口错误由统一拦截器提示 */ } }
onMounted(async () => {
  try {
    const status = await api.onboarding.status()
    needsOnboarding.value = !status.completed
  } catch { needsOnboarding.value = false }
  if (!needsOnboarding.value) await reload()
})
async function finishOnboarding() { needsOnboarding.value = false; await reload() }

const activeTasks = computed(() => tasks.value.filter(t => t.status !== 'done'))
const doneTasks = computed(() => tasks.value.filter(t => t.status === 'done'))
const doneCount = computed(() => doneTasks.value.length)
const donePercent = computed(() => tasks.value.length ? doneCount.value / tasks.value.length * 100 : 0)
const totalMinutes = computed(() => tasks.value.reduce((n,t) => n + (t.planned_minutes || 0), 0))
const selectedTask = computed(() => tasks.value.find(t => t.id === selectedId.value) || null)
const weekMinutes = computed(() => dashboard.value?.week_minutes || 0)
const weekPercent = computed(() => Math.min(100, weekMinutes.value / ((profile.value?.weekly_target_hours || 9) * 60) * 100))
const countdownExams = computed(() => exams.value.filter(e => e.exam_date).sort((a,b) => a.exam_date.localeCompare(b.exam_date)).slice(0,2))
const primaryExam = computed(() => countdownExams.value[0])
const nextExam = computed(() => countdownExams.value[0])
const suggestionText = computed(() => dashboard.value?.weak_modules?.length ? `最近薄弱模块：${dashboard.value.weak_modules.join('、')}。建议先复习到期内容，再安排新学。` : '目前记录不足，先按本周目标和可用时间完成今天安排。')
const suggestionBasis = computed(() => `依据：本周已学习 ${(weekMinutes.value/60).toFixed(1)} 小时，当前有 ${dashboard.value?.due_reviews?.length || 0} 道待复习错题。`)
const studySubject = computed(() => subjects.value.find(s => s.id === studySubjectId.value))
const studyPoints = computed(() => points.value.filter(p => p.subject_id === studySubjectId.value))
const studyPoint = computed(() => studyPoints.value.find(p => p.id === studyPointId.value) || studyPoints.value[0])
const resourcesForSubject = computed(() => resources.value.filter(r => !studySubject.value || r.subject === studySubject.value.name))
const selectedMaterial = computed(() => resources.value.find(r => r.id === selectedMaterialId.value) || null)
const validResources = computed(() => resources.value.filter(r => hasAcquisition(r)))
const workflowSteps = computed(() => {
  const raw = [
    { id: 'goal', no: '01', title: '确定目标与条件', desc: '设定考试年度、地区、学历专业、可用时间和备考目标。', done: Boolean(profile.value && exams.value.length), metric: `已设置 ${exams.value.length} 个考试目标`, action: 'goal' },
    { id: 'scope', no: '02', title: '确定学习范围', desc: '先依据官方大纲确定要学的科目、题型和阶段内容。', done: phases.value.length > 0, metric: `已建立 ${phases.value.length} 个学习阶段`, action: 'scope' },
    { id: 'methods', no: '03', title: '准备方法与资料', desc: '明确每个知识点怎么学、去哪里获得，优先免费可靠来源。', done: validResources.value.length > 0, metric: validResources.value.length ? `已有 ${validResources.value.length} 份资料登记了获取方式` : '还没有资料登记获取来源', action: 'materials' },
    { id: 'plan', no: '04', title: '生成阶段和周计划', desc: '把学习范围拆成当前阶段、每周目标和可执行节奏。', done: tasks.value.length > 0 || monthTasks.value.length > 0, metric: monthTasks.value.length ? `本月已安排 ${monthTasks.value.length} 项学习任务` : '当天和本月还没有任务安排', action: 'plan' },
    { id: 'execute', no: '05', title: '每日执行学习', desc: '打开今天，确定资料和任务，用秒表记录真实学习时长。', done: todayRecords.value.length > 0, metric: todayRecords.value.length ? `今天已有 ${todayRecords.value.length} 条真实学习记录` : '今天还没有学习记录', action: 'execute' },
    { id: 'feedback', no: '06', title: '练习与效果反馈', desc: '记录做题数、正确率、错因和掌握度，形成可判断的学习效果。', done: points.value.some(p => p.last_test_date) || todayRecords.value.some(r => r.exercises > 0), metric: todayRecords.value.some(r => r.exercises > 0) ? '今天已有练习结果可用于分析' : `${points.value.length} 个知识点，等待练习数据`, action: 'feedback' },
    { id: 'adjust', no: '07', title: '复盘并调整下一轮', desc: '依据执行率、薄弱模块和错题到期情况调整后续任务。', done: tasks.value.length > 0 && doneCount.value === tasks.value.length && todayRecords.value.length > 0, metric: doneCount.value === tasks.value.length && tasks.value.length ? '今日任务和记录已经可以进入复盘' : '完成当天记录后再生成可靠调整', action: 'adjust' }
  ]
  let foundCurrent = false
  return raw.map(step => {
    let status = 'upcoming'
    if (step.done) status = 'done'
    else if (!foundCurrent) { status = 'current'; foundCurrent = true }
    return { ...step, status }
  })
})
const flowProgress = computed(() => Math.round(workflowSteps.value.filter(s => s.status === 'done').length / workflowSteps.value.length * 100))
const currentWorkflowStep = computed(() => workflowSteps.value.find(s => s.status === 'current') || workflowSteps.value[workflowSteps.value.length - 1])
function flowActionLabel(action:string){ return ({goal:'编辑备考档案',scope:'查看已定范围',materials:'查看学习方法与链接',plan:'进入阶段日历',execute:'开始今天的学习',feedback:'查看练习与错题',adjust:'查看今日数据'} as any)[action] || '进入下一步' }
function runFlowAction(step:any){ if(!step)return; if(step.action==='goal'){ router.push('/settings');return } if(step.action==='scope'||step.action==='plan'){ view.value='calendar';return } if(step.action==='materials'){ view.value='study';return } if(step.action==='feedback'){ router.push('/review');return } view.value='today' }
const phasePercent = computed(() => { const p = phases.value.find(x => x.name === dashboard.value?.phase?.name); if (!p) return 0; const a=dayjs(),s=dayjs(p.start_date),e=dayjs(p.end_date); return Math.max(0,Math.min(100,Math.round(a.diff(s,'day') / Math.max(1,e.diff(s,'day'))*100))) })
const filteredPositions = computed(() => positions.value)
const selectedPosition = computed(() => positions.value.find(p => p.id === selectedPositionId.value) || positions.value[0])
const calendarTitle = computed(() => dayjs(calendarMonth.value+'-01').format('YYYY 年 M 月'))
const monthDays = computed(() => { const first=dayjs(calendarMonth.value+'-01'); const start=first.startOf('week').add(1,'day'); if(first.day()===0) start.subtract(7,'day'); return Array.from({length:35},(_,i)=>{ const d=start.add(i+(first.day()===0?7:0),'day'); return {key:d.format('YYYY-MM-DD'),day:d.date(),inMonth:d.format('YYYY-MM')===calendarMonth.value} }) })
const selectedCalendarEvents = computed(() => eventsOn(calendarSelected.value))
function eventsOn(key:string){ return [...monthTasks.value.filter(t=>t.task_date===key).map(t=>({title:t.title,kind:'task'})),...exams.value.filter(e=>e.exam_date===key).map(e=>({title:e.name,kind:'exam',estimate:e.date_is_estimate}))] }
function addMonth(m:string,n:number){ return dayjs(m+'-01').add(n,'month').format('YYYY-MM') }
function shortName(n:string){ return n.replace(/^20\d{2}(上半年|下半年|年)?/,'').slice(0,8) }
function daysTo(d:string){ return Math.max(0,dayjs(d).diff(dayjs(today),'day')) }
function weekdayName(d:string){ return ['星期日','星期一','星期二','星期三','星期四','星期五','星期六'][dayjs(d).day()] }
function formatDate(d:string){ return dayjs(d).format('M 月 D 日') }
function clock(s:number){ return `${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}` }
function subjectColor(n:number){ return ['#8d66d8','#28b979','#ff8d4d','#3e8df5','#ef6658'][n%5] }
function knowledgeBySubject(id:number){ return points.value.filter(p=>p.subject_id===id) }
function resourceFor(t:any){ return resources.value.find(r=>r.subject && (t.module||'').includes(r.subject) || r.name.includes(t.module||'__')) }
function taskLabel(t:any){ return t.tag==='补强' ? '补强' : t.tag==='追赶' ? '追赶' : t.status==='doing' ? 'Working' : '新学' }
function taskReasons(t:any){ return [`当前安排：${t.title}，预计 ${t.planned_minutes} 分钟`, `所属模块：${t.module || '综合'}`, `资料状态：${resourceFor(t) ? resourceFor(t).name : '暂未关联资料'}`, `本周已完成 ${(weekMinutes.value/60).toFixed(1)} 小时`] }
function taskStart(i:number){ return clock(19*60+30+[0,35,75][i%3]) }
function eventStyle(i:number){ return { top: (i===0?78:i===1?169:i===2?247:247)+'px', height: `${Math.max(48,(activeTasks.value[i]?.planned_minutes||20)*2.9)}px` } }
function validity(r:any){ const map:any={current:'当前可用',review:'需结合新大纲复核',expired:'已过期或被替代',unverified:'未核对'}; if(map[r.validity_status])return map[r.validity_status]; if(r.need_update) return '待更新'; if(r.year && r.year < new Date().getFullYear()) return '需结合新大纲复核'; return '未核对' }
function hasAcquisition(r:any){ return Boolean((r.access_url||'').trim() || (r.acquisition_note||'').trim()) }
function resourceWhere(r:any){ return r.access_url || r.acquisition_note || r.source || '' }
function accessLabel(type:string){ return ({official_site:'官方网站',course_platform:'正版课程平台',publisher:'出版社或官方教材',bookstore:'正规书店',local_file:'已保存在本地',offline:'线下资料',recommended:'他人推荐，待核对'} as any)[type] || '未填写获取方式' }
function openMaterialDialog(r?:any){ materialForm.value = r ? {...r} : {name:'',subject:studySubject.value?.name||'',material_type:'讲义',source:'',version:'',year:new Date().getFullYear(),price:0,progress:0,is_studied:false,need_update:false,note:'',access_type:'official_site',access_url:'',acquisition_note:'',applicable_exam:'',validity_status:'unverified',verified_at:''}; materialDialog.value=true }
async function saveMaterial(){ if(!materialForm.value.name?.trim())return; savingMaterial.value=true; try{ const payload={...materialForm.value}; delete payload.id; if(payload.verified_at==='')payload.verified_at=null; if(materialForm.value.id){ await api.resources.patch(materialForm.value.id,payload) }else{ const created:any=await api.resources.add(payload); selectedMaterialId.value=created?.id||null } await reload(); materialDialog.value=false; ElMessage.success('资料及获取方式已保存') } finally{ savingMaterial.value=false } }
function moveDay(n:number){ selectedDate.value=dayjs(selectedDate.value).add(n,'day').format('YYYY-MM-DD'); reload() }
function goToday(){ selectedDate.value=today; calendarSelected.value=today; view.value='today'; reload() }
async function toggleTask(t:any){ await api.plan.patchTask(t.id,{status:t.status==='done'?'todo':'done'}); await reload(); ElMessage.success(t.status==='done'?'已恢复任务':'已完成任务') }
async function generateToday(){ await api.plan.generate(selectedDate.value,true); await reload(); ElMessage.success('已生成并保存学习安排') }
function quickAdd(){ ElMessage.info('快速添加入口将在下一步接入任务编辑器') }
function openResource(t:any){ const r=resourceFor(t); if(r){selectedMaterialId.value=r.id;view.value='study'}else{view.value='study';openMaterialDialog()} }
function manageResources(){ router.push('/resources') }
async function changeSubject(id:number){ studySubjectId.value=id; selectedMaterialId.value=null; knowledgeLinkItems.value=await api.resources.knowledgeLinks(studySubject.value?.name||'') }
async function refreshKnowledgeLinks(){ refreshingLinks.value=true; try{ knowledgeLinkItems.value=await api.resources.knowledgeLinks(studySubject.value?.name||''); ElMessage.success('学习渠道已更新') }finally{ refreshingLinks.value=false } }
function openCheckin(){ checkin.value={open:true,stage:'input',status:tasks.value.length&&doneCount.value===tasks.value.length?'done':'partial',text:'',loading:false,proposal:null,plan:null,nextDate:''} }
function sessionTaskSeconds(){ return Object.fromEntries(Object.entries(focus.value.taskSeconds).filter(([,v])=>Number(v)>0)) }
function checkinPayload(){ return {date:selectedDate.value,status:checkin.value.status,text:checkin.value.text,task_seconds:sessionTaskSeconds()} }
async function previewCheckin(){ checkin.value.loading=true; try{ checkin.value.proposal=await api.assistant.previewCheckin(checkinPayload()); checkin.value.stage='report' }finally{ checkin.value.loading=false } }
async function confirmCheckin(){ checkin.value.loading=true; try{ const saved=await api.assistant.confirmCheckin(checkinPayload()); resetSession(); checkin.value.nextDate=saved.next_plan_date; checkin.value.plan=await api.coach.plan(saved.next_plan_date); await reload(); checkin.value.stage='plan' }finally{ checkin.value.loading=false } }
async function applyNextPlan(){ checkin.value.loading=true; try{ await api.coach.applyPlan(checkin.value.nextDate,checkin.value.plan.blocks||[]); checkin.value.open=false; ElMessage.success('已采用明日学习方案'); await reload() }finally{ checkin.value.loading=false } }
function matchPosition(p:any){ const major=p.major||'',edu=p.education||'',mine=profile.value?.major_category||''; if(major && !major.includes('不限') && !major.includes(mine)) return '专业待核对'; if(edu && profile.value?.education && !edu.includes('本科')) return '学历待核对'; return '明确符合' }
function matchExplanation(p:any){ const m=matchPosition(p); return m==='明确符合' ? '已填写学历、专业条件与个人档案初步一致。最终资格以招录单位审核为准。' : '职位表字段与个人档案存在需要人工确认的内容。请查看官方原文并咨询招录单位。' }
async function importPositions(e:Event){ const f=(e.target as HTMLInputElement).files?.[0]; if(!f)return; importing.value=true; try{ const fd=new FormData();fd.append('file',f);fd.append('exam_name','官方职位表导入'); await api.recruitment.importPositions(fd); positions.value=await api.recruitment.positions(); ElMessage.success('职位表已导入'); }finally{ importing.value=false } }
const activeSessionTask = computed(()=>tasks.value.find(t=>t.id===focus.value.activeTaskId)||null)
function tickSession(){ if(focus.value.running && focus.value.activeTaskId){ focus.value.totalSeconds++; focus.value.taskSeconds[focus.value.activeTaskId]=(focus.value.taskSeconds[focus.value.activeTaskId]||0)+1 } }
function ensureSessionTimer(){ if(focus.value.id)clearInterval(focus.value.id); focus.value.id=setInterval(tickSession,1000) }
function startTodayLearning(){
  if(focus.value.totalSeconds>0){ focus.value.open=true; return }
  const task=selectedTask.value||activeTasks.value[0]||tasks.value[0]
  if(task) startFocus(task)
}
function startFocus(t:any){
  if(!t)return
  if(!focus.value.totalSeconds){ focus.value.activeTaskId=t.id; focus.value.open=true; focus.value.running=true; ensureSessionTimer(); return }
  focus.value.activeTaskId=t.id; focus.value.open=true; focus.value.running=true; if(!focus.value.id)ensureSessionTimer()
}
function toggleSessionPause(){ focus.value.running=!focus.value.running }
const focusProgress = computed(()=>{ const expected=Math.max(1,activeTasks.value.reduce((n,t)=>n+(t.planned_minutes||0)*60,0)); return Math.min(100,focus.value.totalSeconds/expected*100) })
function closeFocus(){ focus.value.open=false }
function resetSession(){ if(focus.value.id)clearInterval(focus.value.id); focus.value={open:false,running:false,totalSeconds:0,taskSeconds:{},activeTaskId:null,id:null} }
function finishSessionForCheckin(){ focus.value.running=false; if(focus.value.id)clearInterval(focus.value.id); focus.value.id=null; focus.value.open=false; openCheckin() }
onBeforeUnmount(resetSession)
</script>

<style scoped>
*{box-sizing:border-box}.wb{display:grid;grid-template-columns:188px 1fr;height:100vh;min-width:1120px;color:#202328;background:#f1f2f4;font-family:"Avenir Next","Microsoft YaHei UI",sans-serif;font-size:12px}.sidebar{border-right:1px solid #e0e2e5;background:#f0f1f3;padding:0 12px 14px;display:flex;flex-direction:column}.brand{height:54px;display:flex;align-items:center;gap:9px;padding:0 10px;font-size:15px}.sun{width:26px;height:18px;border-radius:18px 18px 0 0;background:linear-gradient(#ffb66f,#ff7f49);box-shadow:0 8px 0 -7px #ff8050}.sidebar nav{display:grid;gap:2px}.sidebar button{border:0;background:transparent;color:#626974;text-align:left;cursor:pointer}.sidebar nav button,.sub{height:32px;border-radius:6px;padding:0 10px;display:flex;align-items:center;gap:8px}.sidebar nav svg{width:15px}.sidebar button:hover,.sidebar button.on{background:#e3e5e8;color:#30353d}.side-label{font-size:8px;color:#a0a5ae;letter-spacing:.11em;margin:14px 10px 5px}.sub{height:28px;padding-left:28px;font-size:10px}.side-bottom{margin-top:auto;border-top:1px solid #e1e3e6;padding:12px 8px 0;display:flex;gap:8px;color:#8c919b;font-size:9px}.ok-dot{width:6px;height:6px;border-radius:50%;background:#28b979;margin-top:4px}.workspace{display:grid;grid-template-rows:50px 1fr;min-width:0;min-height:0}.toolbar{display:flex;align-items:center;justify-content:space-between;padding:0 16px 0 18px;border-bottom:1px solid #e5e7ea;background:#f1f2f4}.tools{display:flex;align-items:center;gap:5px}.tools button,.tools span{height:28px}.tools button{border:1px solid #dfe2e6;background:#fff;border-radius:5px;min-width:28px;display:grid;place-items:center;cursor:pointer}.tools svg{width:13px}.tools .today-btn{padding:0 9px}.countdown{display:flex;align-items:center;gap:5px;margin:0 6px;font-size:10px;color:#7c838d;white-space:nowrap}.countdown i{width:5px;height:5px;border-radius:50%;background:#ff8d4d}.muted{color:#9298a2;font-size:10px}.avatar{width:25px;height:25px;border-radius:50%;background:#20242a;color:#fff;display:grid;place-items:center}.today-view,.calendar-view,.study-view,.jobs-view{display:grid;min-height:0;overflow:hidden}.today-view{grid-template-columns:188px minmax(380px,1fr) 326px}.objectives,.sub-side{background:#f7f7f8;border-right:1px solid #e5e7ea;padding:18px 14px;overflow:auto}.kicker{font-size:8px;color:#a0a5ad;font-weight:700;letter-spacing:.1em;margin:0}.between{display:flex;align-items:center;justify-content:space-between;gap:10px}.objectives .between{margin-top:15px;font-size:10px}.progress,.day-progress>div{height:4px;background:#e5e7ea;border-radius:9px;overflow:hidden}.progress{margin:8px 0 18px}.progress span,.day-progress span{display:block;height:100%;background:#28b979}.goal{display:grid;grid-template-columns:9px 1fr;gap:8px;margin-bottom:16px}.goal .dot{width:8px;height:8px;border-radius:50%;margin-top:3px}.goal b{display:block;font-size:10px;margin-bottom:3px}.goal small{color:#9096a0;font-size:9px}.suggestion{margin-top:18px;padding:10px;border:1px solid #dfe2e6;border-radius:6px;background:#fff9}.suggestion b{font-size:9px;color:#505862}.suggestion b i{display:inline-block;width:5px;height:5px;border-radius:50%;background:#3e8df5;margin-right:5px}.suggestion p{font-size:8px;line-height:1.55;color:#7b828d}.suggestion button{border:0;background:transparent;color:#2e79df;padding:0;font-size:8px;font-weight:700;cursor:pointer}.suggestion small{display:block;margin-top:7px;color:#7d8590;font-size:8px;line-height:1.5}.today-col{padding:18px 20px;background:#fcfcfd;border-right:1px solid #e5e7ea;overflow:auto}.today-col h1{font-size:18px;margin:0 0 3px}.date-sub{margin:0 0 10px;color:#8c919b;font-size:10px}.day-progress{display:flex;align-items:center;gap:8px;margin-bottom:14px}.day-progress>div{width:112px}.day-progress small{font-size:9px;color:#969ca5}.quick-add{width:100%;height:33px;border:0;border-radius:4px;background:#f0f1f3;color:#999fa8;display:flex;align-items:center;gap:7px;padding:0 10px;cursor:pointer}.quick-add svg{width:12px}.group-title{font-size:8px;color:#9ca2ab;margin:15px 0 5px;letter-spacing:.07em}.task{border-radius:5px;margin-bottom:2px}.task:hover{background:#f5f6f8}.task.selected{background:#f1f6ff}.task-row{display:grid;grid-template-columns:22px 1fr auto;gap:8px;padding:10px 8px;cursor:pointer}.check{width:16px;height:16px;border:1.3px solid #9fa6b0;border-radius:50%;background:#fff;padding:0;display:grid;place-items:center}.check svg{width:10px;opacity:0}.done .check{background:#7d93bd;border-color:#7d93bd;color:#fff}.done .check svg{opacity:1}.task-row b{font-size:11px}.task-row small{display:block;color:#9298a2;font-size:9px;margin-top:4px}.task-row em{font-style:normal;color:#8d939d;font-size:9px}.state{font-size:8px;color:#2d6cc9;background:#eaf4ff;border-radius:4px;padding:2px 5px;margin-left:5px}.detail{margin:0 8px 9px 37px;padding:10px;border:1px solid #dfe8f5;border-radius:5px;background:#fffc}.detail p{font-size:9px;color:#626a76;line-height:1.55;margin:0 0 8px}.resource{display:flex;align-items:center;gap:7px;padding:6px 8px;background:#f1f3f6;border-radius:4px;margin-bottom:9px}.resource svg{width:13px;color:#3e8df5}.resource span{flex:1;font-size:9px;font-weight:650;color:#59616c}.resource button,.link{border:0;background:transparent;color:#2e79df;font-size:9px;cursor:pointer;padding:0}.go{height:27px;border:0;border-radius:4px;background:#3e8df5;color:#fff;display:flex;align-items:center;gap:5px;padding:0 10px;font-size:9px;font-weight:700;cursor:pointer}.go svg{width:11px}.detail ul{font-size:8px;color:#69717c;margin:9px 0 0;padding:8px 0 0 16px;border-top:1px solid #e4e8ee}.schedule{display:grid;grid-template-rows:43px 1fr 72px;min-height:0;background:#fff}.schedule-head{padding:0 15px;border-bottom:1px solid #eceef0;font-size:9px;color:#8e949e}.timeline{position:relative;margin:12px 12px 0 8px;min-height:390px;overflow:auto}.line{position:absolute;left:44px;right:0;height:1px;background:#f0f1f3}.line span{position:absolute;left:-44px;top:-5px;font-size:8px;color:#a2a7af}.event{position:absolute;left:52px;right:2px;border:0;border-radius:4px;background:#dceeff;color:#285d9e;text-align:left;padding:6px 7px;cursor:pointer}.event b,.event small{display:block;font-size:9px;font-style:normal}.event small{font-size:8px;opacity:.72;margin-top:2px}.event.tone-1{background:#dff5ed;color:#206f55}.event.tone-2{background:#fff4cc;color:#8e5a20}.event.sel{box-shadow:0 0 0 2px #3e8df555}.upcoming{border-top:1px solid #e5e7ea;background:#fffaf4;display:flex;align-items:center;gap:10px;padding:10px 14px}.upcoming>strong{width:35px;height:36px;border-radius:5px;background:#ffe6c3;color:#a15d1e;display:grid;place-items:center}.upcoming small,.upcoming b{display:block;font-size:8px}.upcoming b{font-size:10px;margin:2px 0}.upcoming a{font-size:8px;color:#8e5a24}.sub-side h2,.month-head h2,.study-main h2,.jobs-main h2,.material-detail h2,.job-detail h2{margin:5px 0;font-size:18px}.sub-side>p:not(.kicker),.study-main p,.jobs-main p,.material-detail p,.job-detail p{font-size:9px;color:#7f8690;line-height:1.55}.filter,.subject{display:flex;justify-content:space-between;padding:8px 9px;border-radius:5px;color:#68707a;font-size:10px}.filter.on,.subject.on{background:#e2e4e7;color:#30363e;font-weight:700}.calendar-view{grid-template-columns:194px 1fr 278px}.month{display:grid;grid-template-rows:58px 28px 1fr;min-width:0;background:#fcfcfd}.month-head{padding:0 18px}.month-head button{border:1px solid #dfe2e6;background:#fff;border-radius:4px;margin-left:4px}.week-head,.month-grid{display:grid;grid-template-columns:repeat(7,1fr)}.week-head{border-block:1px solid #e5e7ea;background:#fafbfc}.week-head span{text-align:center;padding:7px 0;font-size:8px;color:#9298a2}.month-grid{min-height:0;grid-template-rows:repeat(5,minmax(75px,1fr));background:#fff}.day{border:0;border-right:1px solid #eceef0;border-bottom:1px solid #eceef0;background:#fff;text-align:left;padding:6px;min-width:0;cursor:pointer}.day strong{display:grid;place-items:center;width:22px;height:22px;border-radius:50%;font-size:10px}.day.muted{color:#b4b9c1;background:#fbfbfc}.day.today strong{background:#3e8df5;color:#fff}.day.selected{box-shadow:inset 0 0 0 2px #3e8df580}.day span{display:block;background:#e5f1ff;color:#315f9f;border-radius:3px;padding:2px 4px;margin-top:3px;font-size:7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.day span.exam{background:#fff1e6;color:#995a1b}.calendar-detail,.material-detail,.job-detail{border-left:1px solid #e5e7ea;background:#fff;padding:20px 17px;overflow:auto}.calendar-detail h2,.material-detail h2,.job-detail h2{font-size:19px}.facts,.validity dl{margin:15px 0;padding:12px 0;border-block:1px solid #e5e7ea;display:grid;gap:8px}.facts div{display:flex;justify-content:space-between;font-size:9px;color:#808791}.facts b{color:#444b54}.primary{border:0;border-radius:4px;background:#3e8df5;color:#fff;min-height:31px;padding:0 13px;font-size:10px;font-weight:700;cursor:pointer}.study-view{grid-template-columns:190px 1fr 294px}.subject{width:100%;border:0;background:transparent;cursor:pointer}.study-main,.jobs-main{padding:19px 21px;background:#fcfcfd;overflow:auto;border-right:1px solid #e5e7ea}.study-main header,.jobs-main header{display:flex;justify-content:space-between;gap:15px;margin-bottom:14px}.route,.resource-row{display:grid;gap:4px}.route button{display:grid;grid-template-columns:25px 1fr;gap:8px;align-items:center;border:1px solid transparent;border-radius:5px;background:transparent;text-align:left;padding:8px;cursor:pointer}.route button.on{background:#f1f6ff;border-color:#dbe7fa}.route button.done i{background:#28b979;border-color:#28b979;color:#fff}.route i{width:19px;height:19px;border-radius:50%;border:1px solid #c6cbd2;display:grid;place-items:center;font-style:normal;font-size:8px}.route b,.resource-row b{display:block;font-size:10px}.route small,.resource-row small{color:#8c929b;font-size:8px}.resource-row{grid-template-columns:28px 1fr auto;align-items:center;border:0;background:transparent;text-align:left;padding:8px;cursor:pointer}.resource-row svg{width:16px;color:#3e8df5}.resource-row em{font-style:normal;font-size:8px;color:#277555;background:#e7f8f0;padding:3px 6px;border-radius:4px}.resource-row em.warn{color:#a3601f;background:#fff1e6}.validity{border:1px solid #dfe8e3;background:#f6fbf8;border-radius:6px;padding:11px;margin:14px 0}.validity b{font-size:9px}.validity p{font-size:9px}.validity dl{grid-template-columns:55px 1fr;margin-bottom:0}.validity dt{color:#8b9891}.validity dd{margin:0;color:#4c5b54}.jobs-view{grid-template-columns:210px 1fr 292px}.source{display:grid;grid-template-columns:7px 1fr;gap:7px;padding:7px;text-decoration:none;color:#555d68}.source i{width:6px;height:6px;border-radius:50%;background:#3e8df5;margin-top:4px}.source b,.source small{display:block;font-size:9px}.source small{font-size:7px;color:#959ba4}.import{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px;border:1px solid #e5e7ea;border-radius:6px;background:#fff;margin-bottom:16px}.import input{display:none}.import b{font-size:10px}.job-table{border:1px solid #e5e7ea;border-radius:6px;overflow:hidden;background:#fff}.job-head,.job-table button{display:grid;grid-template-columns:1.3fr .8fr 70px 80px;gap:8px;align-items:center;padding:9px 10px}.job-head{font-size:8px;color:#9399a3;background:#fafbfc}.job-table button{border:0;border-bottom:1px solid #eceef0;background:#fff;text-align:left;cursor:pointer}.job-table button.on{background:#f1f6ff}.job-table b,.job-table small{display:block;font-size:9px}.job-table small{font-size:8px;color:#8f959e}.job-table em{font-style:normal;font-size:7px;color:#287556;background:#e7f8f0;padding:3px 5px;border-radius:4px}.job-table em.maybe{color:#9a5b1e;background:#fff1e6}.linkbtn{display:grid;place-items:center;text-decoration:none}.empty,.settings-fallback{min-height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#8d949e}.empty svg,.settings-fallback svg{width:34px}.empty h3,.settings-fallback h2{font-size:15px;color:#363d46;margin:10px 0 4px}.empty p{max-width:280px}.focus{position:fixed;inset:0;z-index:100;display:grid;grid-template-rows:auto 1fr auto;padding:24px 30px;color:#f1f3f5;background:#11161d}.focus>div:first-child button{border:0;background:#1d232b;color:#aab2bd;border-radius:50%;width:34px;height:34px}.focus-center{display:flex;flex-direction:column;align-items:center;justify-content:center}.ring{width:270px;height:270px;border-radius:50%;border:0;color:#fff;background:conic-gradient(#3e8df5 var(--p),#272e37 0);cursor:pointer;display:grid;place-items:center;position:relative}.ring:before{content:"";position:absolute;inset:9px;border-radius:50%;background:#151b23}.ring span{position:relative;font-size:58px;font-family:Bahnschrift;font-weight:300}.ring small{display:block;font-size:9px;color:#7c8693}.focus-center>small{color:#7c8693}.focus-actions{display:flex;justify-content:center;gap:8px}.focus-actions button{height:36px;border:1px solid #29313b;border-radius:6px;background:#191f27;color:#adb5c0;padding:0 15px}.focus-actions .primary{background:#3e8df5;color:#fff;border-color:#3e8df5}
</style>

<style scoped>
.flow-view{display:grid;grid-template-columns:minmax(0,1fr) 300px;min-height:0;overflow:hidden;background:#fcfcfd}
.flow-main{padding:22px 25px;overflow:auto;border-right:1px solid #e5e7ea}
.flow-head{display:flex;justify-content:space-between;gap:25px;margin-bottom:20px}
.flow-head h1{margin:5px 0 5px;font-size:22px;letter-spacing:-.035em}
.flow-head p:not(.kicker){margin:0;color:#7e8590;font-size:10px}
.flow-total{width:125px;padding-top:4px;text-align:right}
.flow-total strong,.flow-total span{display:block}.flow-total strong{font:600 22px Bahnschrift}.flow-total span{font-size:8px;color:#9298a2}
.flow-total>div{height:4px;border-radius:8px;background:#e5e7ea;margin-top:7px;overflow:hidden}.flow-total i{display:block;height:100%;background:#28b979;border-radius:inherit}
.flow-track{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-bottom:20px}
.flow-step{position:relative;display:grid;grid-template-columns:32px minmax(0,1fr);gap:10px;align-items:start;min-height:104px;padding:12px;border:1px solid #e4e7eb;border-radius:7px;background:#fff;color:#343a43;text-align:left;cursor:pointer;transition:140ms ease}
.flow-step:hover{border-color:#cfd9e8;box-shadow:0 5px 14px rgba(35,55,88,.06)}
.flow-step.done{background:#f8fbf9}.flow-step.current{border-color:#9cc3fb;background:#f4f8ff;box-shadow:0 0 0 2px #3e8df512}
.flow-no{display:grid;place-items:center;width:24px;height:24px;border-radius:50%;border:1px solid #c7ccd3;color:#7c8590;font:650 9px Bahnschrift;background:#fff}
.flow-step.done .flow-no{border-color:#28b979;color:#fff;background:#28b979}.flow-step.current .flow-no{border-color:#3e8df5;color:#fff;background:#3e8df5}
.flow-no svg{width:13px}
.flow-step small{display:block;font-size:7px;color:#969ca5;margin-bottom:4px}
.flow-step.current small{color:#3470c6;font-weight:700}
.flow-step h3{margin:0 0 5px;font-size:11px}
.flow-step p{margin:0 0 7px!important;font-size:9px!important;line-height:1.45!important}
.flow-step em{display:block;font-style:normal;font-size:8px;color:#7e8792}
.parallel-track{display:flex;align-items:center;gap:18px;padding:15px;border:1px solid #e4e7eb;border-radius:7px;background:#f8f9fb}
.parallel-track h2{margin:5px 0 0;font-size:15px}
.parallel-steps{display:grid;flex:1;grid-template-columns:1fr 1fr;gap:7px}
.parallel-steps button{display:grid;grid-template-columns:25px 1fr;gap:8px;align-items:center;border:1px solid #e2e5e9;border-radius:5px;background:#fff;padding:9px;text-align:left;cursor:pointer}
.parallel-steps i{display:grid;place-items:center;width:21px;height:21px;border-radius:50%;background:#e7f8f0;color:#1c9165;font-style:normal;font-size:9px;font-weight:700}
.parallel-steps i.pending{background:#eaf4ff;color:#2d6bc4}.parallel-steps svg{width:12px}
.parallel-steps b,.parallel-steps small{display:block;font-size:9px}.parallel-steps small{font-size:7px;color:#8d949e;margin-top:3px}
.flow-side{padding:21px 17px;overflow:auto;background:#f7f7f8}
.next-card,.evidence-card{border:1px solid #e2e5e9;border-radius:7px;background:#fff;padding:14px;margin-bottom:11px}
.next-card h2{margin:8px 0 6px;font-size:18px}.next-card>p:not(.kicker){font-size:9px;color:#747c87;line-height:1.55}
.next-evidence{padding:10px 0;margin:13px 0;border-block:1px solid #e9ebee}.next-evidence b,.next-evidence span{display:block}.next-evidence b{font-size:8px;color:#858c96;margin-bottom:4px}.next-evidence span{font-size:9px;color:#404852}
.next-card .primary{width:100%}
.evidence-card>div{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #eff1f3;font-size:9px;color:#7c838d}.evidence-card>div:last-child{border-bottom:0}.evidence-card b{color:#343a43;font-family:Bahnschrift;font-size:11px}
.method-flow{display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin-bottom:18px}
.method-flow>div{position:relative;padding:9px 8px;border:1px solid #e4e7eb;border-radius:6px;background:#fff;min-width:0}
.method-flow i{display:grid;place-items:center;width:19px;height:19px;border-radius:50%;background:#eaf4ff;color:#2d6bc4;font-size:8px;font-style:normal;font-weight:700;margin-bottom:6px}
.method-flow b,.method-flow span,.method-flow small{display:block}
.method-flow b{font-size:9px;margin-bottom:3px}.method-flow span{font-size:8px;color:#747c87}.method-flow small{font-size:7px;color:#9a9fa8;margin-top:5px;line-height:1.35}
.refresh-links{border:0;background:transparent;color:#2e79df;font-size:8px;font-weight:700;cursor:pointer}
.refresh-links:disabled{opacity:.5}
.link-badges{display:flex;flex-direction:column;gap:3px;align-items:flex-start}
.link-kind,.cost,.reliability{border-radius:4px;font-size:7px;font-weight:680;padding:2px 5px;white-space:nowrap}
.cost{color:#1e7755;background:#e7f8f0}.cost.paid{color:#9c5c1f;background:#fff1e6}
.reliability{color:#515b69;background:#eef1f5}.reliability.official{color:#285d9e;background:#e6f1ff}.reliability.commercial{color:#825b20;background:#fff2df}.reliability.community{color:#8b4c4c;background:#fbeaea}
.resource-row.selected{background:#f1f6ff}
.link-note{font-size:8px;color:#9197a0}
.knowledge-links{display:grid;gap:7px;margin-bottom:18px}
.knowledge-links>a{display:grid;grid-template-columns:82px minmax(0,1fr) auto;gap:10px;align-items:center;padding:11px 12px;border:1px solid #e4e7eb;border-radius:6px;background:#fff;text-decoration:none;color:#343a43;transition:140ms ease}
.knowledge-links>a:hover{border-color:#cbdcf5;background:#f8fbff;box-shadow:0 4px 13px rgba(35,73,125,.06)}
.knowledge-links .link-kind{justify-self:start;padding:4px 7px;border-radius:5px;background:#eaf4ff;color:#2d6bc4;font-size:8px;font-weight:700;white-space:nowrap}
.knowledge-links b{display:block;font-size:11px;margin-bottom:4px}
.knowledge-links p{margin:0 0 5px!important;color:#6e7681!important;font-size:9px!important}
.knowledge-links small{display:block;color:#9298a2;font-size:8px;line-height:1.45}
.knowledge-links em{font-style:normal;color:#2e79df;font-size:9px;font-weight:700;white-space:nowrap}
.link-safe{margin-top:12px!important;padding:9px 10px;border-radius:5px;background:#f3f5f8;color:#7b828d!important}
.source-empty{display:flex;flex-direction:column;align-items:center;text-align:center;padding:34px 18px;color:#858c96}
.source-empty svg{width:32px;color:#aeb4bd}
.source-empty b{font-size:11px;color:#3d444d;margin:10px 0 5px}
.source-empty p{max-width:330px;margin:0 0 13px;font-size:9px;line-height:1.6}
.acquisition a.linkbtn{margin-top:11px}
.secondary{width:100%;min-height:31px;border:1px solid #dfe2e6;border-radius:4px;background:#fff;color:#59616c;font-size:10px;cursor:pointer}
.modal-mask{position:fixed;inset:0;z-index:120;background:rgba(20,26,34,.38);display:grid;place-items:center;padding:24px}
.material-modal{width:min(610px,92vw);max-height:88vh;overflow:auto;background:#fff;border-radius:9px;box-shadow:0 20px 60px rgba(17,24,34,.25);padding:20px 22px}
.material-modal h2{font-size:18px;margin:0}
.material-modal>p{font-size:10px;color:#7e8590;margin:7px 0 15px}
.material-modal label{display:grid;gap:5px;margin-bottom:11px;font-size:9px;font-weight:650;color:#535a65}
.material-modal input,.material-modal select,.material-modal textarea{width:100%;border:1px solid #d9dde4;border-radius:5px;background:#fff;padding:8px 9px;color:#343a43;font:inherit;font-weight:400;outline:none}
.material-modal input:focus,.material-modal select:focus,.material-modal textarea:focus{border-color:#3e8df5;box-shadow:0 0 0 2px #3e8df526}
.material-modal textarea{resize:vertical}
.material-modal .form-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.material-modal .close{width:28px;height:28px;border:0;border-radius:50%;background:#f0f2f5;font-size:18px;color:#69717c;cursor:pointer}
.modal-actions{display:flex;justify-content:flex-end;gap:7px;margin-top:8px}
.modal-actions button{height:32px;padding:0 13px;border:1px solid #d9dde4;border-radius:5px;background:#fff;cursor:pointer}
.modal-actions .primary{background:#3e8df5;border-color:#3e8df5;color:#fff;font-weight:700}
.checkin-trigger{width:100%;height:31px;margin-top:7px;border:1px solid #bfd5f7;border-radius:5px;background:#f4f8ff;color:#2e6fce;font-size:9px;font-weight:700;cursor:pointer}
.checkin-trigger:hover{background:#e9f3ff}
.session-bar{display:flex;align-items:center;gap:6px;margin-top:7px;padding:8px 9px;border:1px solid #cddff8;border-radius:6px;background:#f4f8ff}.session-bar>div{flex:1;min-width:0}.session-bar b,.session-bar small{display:block}.session-bar b{font:650 10px Bahnschrift}.session-bar small{font-size:8px;color:#75808e;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.session-bar button{height:25px;border:1px solid #c9dbf4;border-radius:4px;background:#fff;color:#2e6fce;font-size:8px;cursor:pointer}
.session-tasks{display:flex;flex-wrap:wrap;justify-content:center;gap:5px;margin-top:17px;max-width:510px}.session-tasks button{display:flex;align-items:center;gap:8px;padding:6px 9px;border:1px solid #2a323d;border-radius:6px;background:#171d25;color:#919ba9;font-size:9px;cursor:pointer}.session-tasks button.on{border-color:#5592f7;color:#fff;background:#1c2b42}.session-tasks b{font-family:Bahnschrift;font-weight:500}
.checkin-modal{width:min(590px,92vw);max-height:88vh;overflow:auto;background:#fff;border-radius:9px;box-shadow:0 20px 60px rgba(17,24,34,.25);padding:20px 22px}
.checkin-modal h2{font-size:18px;margin:0}.checkin-modal>.between button,.checkin-modal .close{width:28px;height:28px;border:0;border-radius:50%;background:#f0f2f5;font-size:18px;cursor:pointer}
.checkin-modal>p,.checkin-lead{font-size:10px;color:#747c87;line-height:1.6;margin:9px 0 14px}
.checkin-status{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;margin-bottom:12px}
.checkin-status button{padding:10px;border:1px solid #dfe2e6;border-radius:6px;background:#fff;text-align:left;cursor:pointer}
.checkin-status button.on{border-color:#3e8df5;background:#f1f7ff;box-shadow:0 0 0 2px #3e8df514}
.checkin-status b,.checkin-status small{display:block}.checkin-status b{font-size:10px}.checkin-status small{font-size:8px;color:#858c96;margin-top:4px}
.checkin-modal textarea{width:100%;border:1px solid #d9dde4;border-radius:6px;padding:9px;font:inherit;resize:vertical}
.checkin-summary{padding:12px;border:1px solid #dfe8f3;border-radius:7px;background:#f7fbff}
.checkin-summary>b{display:block;font-size:10px;line-height:1.55;margin-bottom:10px;color:#315f9e}
.checkin-summary>div{display:flex;justify-content:space-between;padding:7px 0;border-top:1px solid #e4ebf3;font-size:9px;color:#6d7580}.checkin-summary strong{color:#343a43}
.plan-preview{display:grid;gap:6px;margin-bottom:11px}.plan-preview article{display:grid;grid-template-columns:8px 1fr;gap:9px;padding:9px;border:1px solid #e4e7eb;border-radius:6px}.plan-preview i{width:7px;height:7px;border-radius:50%;background:#3e8df5;margin-top:4px}.plan-preview b,.plan-preview small{display:block;font-size:10px}.plan-preview small{font-size:8px;color:#9096a0;margin-top:3px}.plan-preview p{font-size:8px;color:#767e89;margin:5px 0 0}
.plan-reasons{padding:10px;border-radius:6px;background:#f5f6f8;font-size:9px;color:#66707c}.plan-reasons b{font-size:9px;color:#444b55}.plan-reasons ul{margin:6px 0 0;padding-left:15px;line-height:1.55}
@media(max-width:1100px){
  .wb{min-width:820px;grid-template-columns:150px 1fr}
  .sidebar{padding-left:7px;padding-right:7px}
  .brand{font-size:13px}
  .side-label{margin-left:7px}
  .sub{padding-left:20px}
  .today-view{grid-template-columns:140px minmax(285px,1fr) 235px}
  .calendar-view{grid-template-columns:145px minmax(0,1fr) 215px}
  .study-view{grid-template-columns:145px minmax(0,1fr) 225px}
  .jobs-view{grid-template-columns:150px minmax(0,1fr) 225px}
  .flow-view{grid-template-columns:minmax(0,1fr) 225px}
  .flow-main,.jobs-main,.study-main{padding-left:16px;padding-right:16px}
  .countdown:nth-of-type(2){display:none}
}
</style>
