"""KBA user study - web app (run:  streamlit run user_study/app.py  from the code/ folder).

Flow: sign-in (or researcher setup) -> consent -> background -> warm-up
-> 4 tasks (2 per assistant: one programming, one math) -> final questions.
Each task: the assistant delivers a solution (condition A or K), the participant rates understanding, then,
with the assistant's text hidden, answers questions (code, version 2: two "what does it return" questions
and one multiple-choice question; math: two new problems). Everything is logged to user_study/data/P###.jsonl
and user_study/data/tasks/P###.csv (and copied to the data repository when running on Streamlit Cloud).
Version 2: the session state is saved at every step, so reloading the page (or signing in again with the
same nickname) continues the same session instead of starting a new one.
The interface is available in English and Chinese (texts in i18n.py); code comments are translated.
"""
import os, sys, time
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study_core as S
import i18n

ss = st.session_state
LIKERT5 = [1, 2, 3, 4, 5]
LIKERT7 = [1, 2, 3, 4, 5, 6, 7]
lang = ss.get("lang", "en")
st.set_page_config(page_title=i18n.UI[lang]["page_title"], layout="centered")


def T(key, **kw):
    s = i18n.UI[ss.get("lang", "en")][key]
    return s.format(**kw) if kw else s


def zh():
    return ss.get("lang", "en") == "zh"


def C_question(q):           # study content: question text
    return i18n.QUESTION_ZH.get(q, q) if zh() else q


def C_prompt(tid):
    return i18n.TASK_PROMPT_ZH.get(tid, S.ITEMS["tasks"][tid]["prompt"]) if zh() else S.ITEMS["tasks"][tid]["prompt"]


def C_solution(tid, pid):
    en = S.ITEMS["tasks"][tid]["paths"][pid]["solution"]
    return i18n.SOLUTION_ZH.get((tid, pid), en) if zh() else en


def C_concept(cid, d=None):
    return S.concept_name(cid, d, ss.get("lang", "en"))


RESUME_KEYS = ["step", "lang", "pnum", "via_link", "show_number", "assign", "task_queue", "task_i", "recaps",
               "profile", "years", "ratings", "cur", "plan", "checks", "check_i", "check_results", "shown_path",
               "switched", "switch_k", "t_warm", "t_assist", "t_tests", "nick", "pilot"]


def persist():
    """Save where the participant is (see study_core.save_state)."""
    if "pnum" not in ss:
        return
    state = {k: ss[k] for k in RESUME_KEYS if k in ss}
    state["recaps"] = {str(k): v for k, v in ss.get("recaps", {}).items()}
    if "ukm" in ss:
        state["ukm"] = S.ukm_dump(ss.ukm)
    S.save_state(ss.pnum, state)


def restore(state):
    for k, v in state.items():
        if k == "ukm":
            ss.ukm = S.ukm_load(v)
        elif k == "recaps":
            ss.recaps = {int(a): b for a, b in v.items()}
        else:
            ss[k] = v
    ss.focus_prev = {"away_n": 0, "away_s": 0.0}      # the page counter starts again from 0 after a reload
    ss.check_feedback = None
    ss.just_resumed = True


def go(step):
    ss.step = step
    persist()
    st.rerun()


def rerun_saved():
    persist()
    st.rerun()


def set_link_params(pnum, lang):
    """Put the participant's personal link in the address bar, so a reload continues this session."""
    params = {"p": str(pnum), "lang": lang, "k": S.link_token(pnum, lang)}
    try:
        st.query_params.from_dict(params)
    except Exception:
        try:
            st.experimental_set_query_params(**params)
        except Exception:
            pass


def init_session(pnum, lang, via, nick=None, pilot=False):
    """A fresh session for participant number pnum (new, or a claimed number that never got started)."""
    ss.lang, ss.pnum, ss.via_link, ss.show_number = lang, pnum, via != "researcher", via == "signin"
    ss.nick, ss.pilot = nick, pilot
    ss.recaps = {1: [], 2: []}
    ss.assign = S.assignment(pnum)
    ss.task_queue = [(b, blk["condition"], tid) for b, blk in enumerate(ss.assign["blocks"]) for tid in blk["tasks"]]
    ss.task_i = 0
    set_link_params(pnum, lang)
    L("session_start", assignment=ss.assign, lang=lang, via=via, pilot=pilot, version=S.VERSION)
    go("consent")


def resume_or_init(pnum, lang, via, nick=None, pilot=False):
    state = S.load_state(pnum)
    if state and state.get("step") not in (None, "setup"):
        restore(state)
        set_link_params(ss.pnum, ss.lang)
        L("resume", step=ss.step, via=via)
        st.rerun()
    init_session(pnum, lang, via, nick, pilot)


def L(event, **kw):
    S.log(ss.pnum, event, **kw)


def code_of(tid, pid):
    p = S.ITEMS["tasks"][tid]["paths"][pid]
    return p.get("solution_zh", p["solution"]) if zh() else p["solution"]


def show_steps(tid, pid):
    """Version 6: a math method as a numbered derivation (KBA, when the method is new to the user, or on request)."""
    steps = i18n.MATH_STEPS_ZH[(tid, pid)] if zh() else S.ITEMS["tasks"][tid]["paths"][pid]["steps"]
    with st.container(border=True):
        st.markdown("\n".join(f"{i}. {x}" for i, x in enumerate(steps, 1)))


def show_solution(domain, tid, pid):
    if domain == "code":
        st.code(code_of(tid, pid), language="python")
    else:
        with st.container(border=True):
            st.markdown(C_solution(tid, pid))


FOCUS_JS = """
<script>
const P = window.parent;
if (!P.__kbaFocus) {
  P.__kbaFocus = {n: 0, ms: 0, since: null};
  const away = () => { if (P.__kbaFocus.since === null) P.__kbaFocus.since = Date.now(); };
  const back = () => { const f = P.__kbaFocus; if (f.since !== null) { f.n += 1; f.ms += Date.now() - f.since; f.since = null; } };
  P.addEventListener("blur", away); P.addEventListener("focus", back);
  P.document.addEventListener("visibilitychange", () => P.document.visibilityState === "hidden" ? away() : back());
  const setter = Object.getOwnPropertyDescriptor(P.HTMLInputElement.prototype, "value").set;
  P.setInterval(() => {
    const v = JSON.stringify({n: P.__kbaFocus.n, ms: P.__kbaFocus.ms});
    P.document.querySelectorAll('input[aria-label="kba_focus"]').forEach(el => {
      if (el.value !== v) { setter.call(el, v); el.dispatchEvent(new Event("input", {bubbles: true})); }
    });
  }, 500);
  const css = P.document.createElement("style");
  css.textContent = 'div[data-testid="stTextInput"]:has(input[aria-label="kba_focus"]) {display: none;}';
  P.document.head.appendChild(css);
}
</script>
"""


def focus_tracker():
    import streamlit.components.v1 as components
    components.html(FOCUS_JS, height=0)


SCROLL_JS = """<script>
(function () {   // view: %s
  const d = window.parent.document;
  const top = () => {
    for (const sel of ['[data-testid="stMain"]', '[data-testid="stAppViewContainer"]', 'section.main']) {
      const el = d.querySelector(sel);
      if (el) { el.scrollTop = 0; }
    }
    window.parent.scrollTo(0, 0);
  };
  top(); setTimeout(top, 150); setTimeout(top, 600);
})();
</script>"""


def scroll_to_top():
    """Back to the top of the page whenever a new page or a new explanation is shown (Streamlit keeps the scroll
    position on a rerun). The component only runs again when the view changes, not on every rerun."""
    import streamlit.components.v1 as components
    view = f"{ss.step}|{ss.get('task_i')}|{ss.get('check_i')}|{(ss.get('cur') or {}).get('escalate_choice')}"
    components.html(SCROLL_JS % view, height=0)


def focus_field(form_key):
    """Hidden field inside a form: the page script fills in how often / how long the participant left the page."""
    return st.text_input("kba_focus", key=f"focus_{form_key}", label_visibility="collapsed")


def read_focus(raw):
    import json as _j
    try:
        d = _j.loads(raw or "{}")
        return {"away_n": int(d.get("n", 0)), "away_s": round(int(d.get("ms", 0)) / 1000, 1)}
    except (ValueError, TypeError):
        return {"away_n": None, "away_s": None}


def tutor_url(code):
    """Python Tutor link that opens the example ready to step through."""
    from urllib.parse import quote
    return ("https://pythontutor.com/visualize.html#code=" + quote(code, safe="") +
            "&cumulative=false&curInstr=0&heapPrimitives=nevernest&mode=display&origin=opt-frontend.js&py=3"
            "&rawInputLstJSON=%5B%5D&textReferences=false")


def show_primer(cid, full=True):
    """full=False (version 6): only the short note on the idea, as a typical assistant adds under its answer;
    full=True: the note with a worked example, step-by-step trace and links (KBA's teaching, or on request)."""
    st.info(f"**{C_concept(cid)}**{'：' if zh() else '. '}" + S.primer_text(cid, ss.get("lang", "en")))
    pr = S.ITEMS["primers"].get(cid, {})
    ex = pr.get("example")
    if ex and full:
        ex = i18n.EXAMPLE_ZH.get(cid, ex) if zh() else ex
        is_code = cid in S.DOM["code"]["cs"].concepts
        st.caption(T("example"))
        if is_code:
            st.code(ex, language="python")
        else:                                   # a math example is a formula, not a program
            with st.container(border=True):
                st.markdown(ex)
        steps = i18n.STEPS_ZH.get(cid) if zh() else pr.get("steps")
        if steps:
            st.markdown(T("step_by_step") + "\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(steps, 1)))
        links = [f"[{l['title']}]({l['url']})" for l in pr.get("links", {}).get(ss.get("lang", "en"), [])]
        if is_code:
            links.append(f"[{T('tutor')}]({tutor_url(ex)})")
        if links:
            st.caption(T("more_help") + " · ".join(links))


# ------------------------------------------------------------------ 0. researcher setup
if "step" not in ss:
    ss.step = "setup"
if ss.step not in ("setup",):
    focus_tracker()
    scroll_to_top()

def get_query_params():
    """Read ?p=..&lang=..&k=.. in a way that works across Streamlit versions."""
    qp = {}
    try:
        qp = {k: st.query_params.get(k) for k in st.query_params.keys()}
    except Exception:
        pass
    if not qp:
        try:
            qp = {k: (v[0] if isinstance(v, list) else v) for k, v in st.experimental_get_query_params().items()}
        except Exception:
            pass
    return qp


if ss.pop("just_resumed", False) and ss.step != "setup":
    st.success(T("resumed"))

if ss.step == "setup":
    qp = get_query_params()
    if qp.get("p"):
        q_lang = qp.get("lang", "en")
        ss.lang = q_lang if q_lang in i18n.LANGS else "en"
        pnum = S.check_link(qp.get("p"), q_lang, qp.get("k", ""))
        if pnum is None:
            st.error(T("bad_link")); st.stop()
        state = S.load_state(pnum)
        if state and state.get("step") == "done":
            st.success(T("already_done")); st.stop()
        if state and not S.state_compatible(state):
            st.warning(T("old_version")); st.stop()
        if state:
            resume_or_init(pnum, q_lang, "link")
        if pnum in S.used_ids():
            st.error(T("link_used")); st.stop()
        S.register_id(pnum)
        init_session(pnum, ss.lang, "link")
    if S.REMOTE:
        # one shared address: participants sign in with a nickname and the access code, and get the next number
        st.title("Welcome / 欢迎")
        offer = ss.get("resume_offer")
        if offer:                                   # same nickname started before: continue or start anew
            ss.lang = offer["lang_now"]
            mins = max(1, int((time.time() - offer["t"]) / 60))
            ago = T("ago_min", n=mins) if mins < 120 else T("ago_h", n=mins // 60)
            st.info(T("resume_q", p=offer["pnum"], ago=ago))
            c1, c2 = st.columns(2)
            if c1.button(T("resume_yes", p=offer["pnum"]), type="primary"):
                ss.resume_offer = None
                resume_or_init(offer["pnum"], offer["lang_now"], "signin-resume", offer["nick"], offer["pilot"])
            if c2.button(T("resume_no")):
                ss.resume_offer = None
                ss.force_new = True
                st.rerun()
            st.stop()
        with st.form("signin"):
            lang_label = st.radio("Language / 语言", list(i18n.LANGS.values()), horizontal=True)
            nick = st.text_input("Nickname (please do not use your real name) / 昵称（请不要填写真实姓名）",
                                 value=ss.get("nick_typed", ""))
            st.caption(i18n.UI["en"]["nickname_help"] + "  \n" + i18n.UI["zh"]["nickname_help"])
            code = st.text_input("Access code / 访问码", value=ss.get("code_typed", ""))
            ok = st.form_submit_button("Start / 开始")
        if ok or ss.get("force_new"):
            if ok:
                ss.lang = {v: k for k, v in i18n.LANGS.items()}[lang_label]
                ss.nick_typed, ss.code_typed = (nick or "").strip(), (code or "").strip()
            nick, code = ss.get("nick_typed", ""), ss.get("code_typed", "")
            if not nick or len(nick) > 30:
                st.error(T("need_nick")); st.stop()
            if code.upper() != S.access_code():
                st.error(T("bad_code")); st.stop()
            ok_store, msg = S.storage_check()
            if not ok_store:
                st.error("The study cannot save answers right now. Please contact the researcher. / "
                         "目前无法保存答题数据，请联系研究者。\n\n" + msg)
                st.stop()
            pilot = qp.get("pilot") == "1"
            if not ss.get("force_new"):
                rec = S.resume_lookup(nick)
                if rec and not rec.get("finished") and time.time() - rec.get("t", 0) < 48 * 3600 \
                        and (int(rec["pnum"]) >= 900) == pilot and S.state_compatible(S.load_state(int(rec["pnum"]))):
                    ss.resume_offer = {**rec, "nick": nick, "pilot": pilot, "lang_now": ss.lang}
                    st.rerun()
            ss.force_new = False
            with st.spinner("..."):
                pnum = S.allocate_id(900, 999) if pilot else S.allocate_id(1, 900)
                S.resume_save(nick, pnum, ss.lang)
                S.save_nickname(pnum, nick)
            init_session(pnum, ss.lang, "signin", nick, pilot)
        st.stop()
    st.title("Researcher setup / 研究者设置")
    st.caption("Fill this in before the participant sits down. / 请在参与者坐下之前填写。")
    nxt = S.next_free()
    st.caption(f"Next unused number / 下一个未使用的编号: **{nxt}**  (pilot / 试测: 900+)")
    with st.form("setup"):
        pnum = st.number_input("Participant number / 参与者编号", min_value=1, max_value=999, step=1, value=nxt)
        lang_label = st.radio("Language / 语言", list(i18n.LANGS.values()), horizontal=True)
        lang_pick = {v: k for k, v in i18n.LANGS.items()}[lang_label]
        ok = st.form_submit_button("Start / 开始")
    if ok:
        pnum = int(pnum)
        ss.lang = lang_pick
        if pnum in S.used_ids():
            st.error(T("used", p=pnum))
        else:
            S.register_id(pnum)
            init_session(pnum, lang_pick, "researcher")

# ------------------------------------------------------------------ 1. consent
elif ss.step == "consent":
    st.title(T("consent_title"))
    st.markdown(T("consent_body"))
    if ss.get("show_number"):
        st.success(T("your_number", p=ss.pnum))
        st.caption(T("nick_note"))
    if ss.get("via_link"):
        st.markdown(T("remote_note"))
        st.caption(T("reload_note"))
    with st.form("consent"):
        agree = st.checkbox(T("agree"))
        ok = st.form_submit_button(T("continue"))
    if ok:
        if not agree:
            st.warning(T("need_agree"))
        else:
            L("consent", agree=True)
            go("background")

# ------------------------------------------------------------------ 2. background
elif ss.step == "background":
    st.title(T("bg_title"))
    with st.form("bg"):
        profile = st.text_area(T("bg_profile"))
        years_local = st.selectbox(T("bg_years"), T("years"))
        st.markdown(T("bg_rate"))
        ratings = {cid: st.radio(i18n.SELF_RATED_ZH.get(cid, label) if zh() else label, LIKERT5, index=2,
                                 horizontal=True, key=f"r_{cid}") for label, cid, _ in S.SELF_RATED}
        ok = st.form_submit_button(T("continue"))
    if ok:
        years = i18n.UI["en"]["years"][T("years").index(years_local)]
        ss.profile, ss.years, ss.ratings = profile, years, ratings
        L("background", profile=profile, years=years, ratings=ratings)
        if S.is_expert(years):                 # version 3: the harder programming task for experienced programmers
            ss.task_queue = S.expert_queue(ss.task_queue)
            for blk in ss.assign["blocks"]:
                blk["tasks"] = [S.ITEMS.get("expert_swap", {}).get(t, t) for t in blk["tasks"]]
            L("assignment_update", expert=True, assignment=ss.assign)
        ss.t_warm = time.time()
        go("warmup")

# ------------------------------------------------------------------ 3. warm-up
elif ss.step == "warmup":
    st.title(T("warm_title"))
    st.markdown(T("warm_intro"))
    with st.form("warm"):
        ans, dk = {}, {}
        for k, w in enumerate(S.warmup_items(S.is_expert(ss.get("years", "")))):
            if w["domain"] == "code":
                st.markdown(f"**{k + 1}.** {T('warm_code_q')}")
                st.code(w["code"], language="python")
                ans[w["id"]] = st.text_input(T("printed"), key=f"w_{w['id']}")
            else:
                st.markdown(f"**{k + 1}.** {C_question(w['question'])}")
                ans[w["id"]] = st.text_input(T("your_answer"), key=f"w_{w['id']}")
            dk[w["id"]] = st.checkbox(T("dont_know"), key=f"dk_{w['id']}")
        fraw = focus_field("warm")
        ok = st.form_submit_button(T("continue"))
    if ok:
        ans = {i: ("" if dk[i] else a) for i, a in ans.items()}
        ukm, used = S.build_ukm(ss.profile, ss.ratings, ans, expert=S.is_expert(ss.get("years", "")),
                                years=ss.get("years", "") if S.VERSION >= 6 else None)
        ss.ukm = ukm
        ss.focus_prev = read_focus(fraw) if read_focus(fraw)["away_n"] is not None else {"away_n": 0, "away_s": 0.0}
        L("warmup", answers=ans, dont_know=[i for i, v in dk.items() if v], graded=used, structured_profile=S.structured_profile(ss.get("years", ""), ss.ratings) if S.VERSION >= 6 else None, seconds=round(time.time() - ss.t_warm, 1), ukm=S.snapshot(ukm),
          focus=read_focus(fraw))
        go("howto")

elif ss.step == "howto":
    st.title(T("how_title"))
    if S.VERSION >= 6:                     # version 6: only what to do and what to keep in mind
        st.markdown(T("how_body6"))
    else:
        st.markdown(T("how_body"))
        with st.container(border=True):
            st.markdown(T("how_example"))
            st.markdown(T("how_ex_task"))
            st.code("def largest(nums):\n best = nums[0]\n for x in nums[1:]:\n  if x > best:\n   best = x\n return best", language="python")
            st.markdown(T("how_ex_q1"))
            st.markdown(T("how_ex_mod"))
        st.markdown(T("how_formats"))
    if st.button(T("how_start"), type="primary"):
        L("howto_read")
        go("task_intro")

elif ss.step == "switch":
    name = T("assistant", k=ss.switch_k)
    st.title(T("switch_title", name=name))
    st.markdown(T("switch_body", name=name))
    if st.button(T("continue"), type="primary"):
        ss.switched = ss.switch_k
        go("task_intro")

# ------------------------------------------------------------------ 4. tasks
elif ss.step == "task_intro":
    if ss.task_i >= len(ss.task_queue):
        go("final")
    b, cond, tid = ss.task_queue[ss.task_i]
    k_now = 1 if ss.assign["names"][cond].endswith("1") else 2
    if k_now == 2 and ss.get("switched") != 2:
        ss.switch_k = 2
        go("switch")
    dom = S.domain_of_task(tid)
    ss.cur = {"block": b, "condition": cond, "task": tid, "domain": dom,
              "assistant": ss.assign["names"][cond], "k": 1 if ss.assign["names"][cond].endswith("1") else 2}
    ss.plan = S.plan_delivery(cond, tid, ss.ukm)
    ss.checks = [S.make_check(c, ss.pnum, dom, ss.lang) for c in ss.plan["scaffold"]]
    ss.check_i, ss.check_results, ss.shown_path = 0, [], ss.plan["path"]
    ss.t_assist = time.time()
    L("task_start", **ss.cur, plan=ss.plan)
    go("assist")

elif ss.step == "assist":
    cur, plan, task = ss.cur, ss.plan, S.ITEMS["tasks"][ss.cur["task"]]
    st.caption(T("task_n", i=ss.task_i + 1, n=len(ss.task_queue)))
    st.title(T("assistant", k=cur["k"]))
    if cur["domain"] == "code":
        st.markdown(T("task_code", prompt=C_prompt(cur["task"]), entry=task["entry"]))
    else:
        st.markdown(T("task_math", prompt=C_prompt(cur["task"])))

    # --- version 6, KBA teaching on one page: every idea to teach, most basic first, then one quick check on each
    #     idea the solution itself uses beyond the basics (at most 2); basic ideas are explained, not tested
    if plan["condition"] == "K" and S.VERSION >= 6 and ss.check_i < len(ss.checks):
        fp = S.ITEMS["tasks"][cur["task"]]["paths"][ss.shown_path]["footprint"]
        key = [c for c in ss.checks if c["concept"] in fp and S._tier(c["concept"], cur["domain"]) != "intro"][-2:]
        n = len(ss.checks)
        st.markdown(T("before_show") if n == 1 else T("before_show_n", n=n))
        for i, chk in enumerate(ss.checks, 1):
            if n > 1:
                st.caption(T("teach_progress", i=i, n=n))
            show_primer(chk["concept"])
        rev = [c for c in dict.fromkeys(x for chk in ss.checks for x in
               S.review_concepts(chk["concept"], cur["domain"], {c["concept"] for c in ss.checks}))]
        if rev:
            with st.expander(T("review_basics")):
                for c in rev:
                    show_primer(c)
        with st.form(f"teach_{ss.task_i}"):
            picks = []
            if key:
                st.markdown(T("quick_check2"))
            for j, chk in enumerate(key, 1):
                st.markdown(f"{j}. " + C_question(chk["question"]) if len(key) > 1 else C_question(chk["question"]))
                if chk.get("code"):
                    st.code(chk["code"], language="python")
                st.markdown("  \n".join(f"**{o['label']}.** {C_question(o['text'])}" for o in chk["options"]))
                picks.append(st.radio(T("your_answer"), [o["label"] for o in chk["options"]], index=None, horizontal=True,
                                      key=f"chkpick_{ss.task_i}_{j}"))
            ok = st.form_submit_button(T("submit_answer") if key else T("to_solution"))
        if ok and any(p is None for p in picks):
            st.warning(T("pick_abc"))
        elif ok:
            fb = []
            for chk, pick in zip(key, picks):
                passed = pick == chk["correct"]
                ss.check_results.append({"concept": chk["concept"], "pick": pick, "correct": chk["correct"], "pass": passed})
                if passed:
                    S.write_back(ss.ukm, cur["domain"], chk["concept"])
                L("check", task=cur["task"], concept=chk["concept"], pick=pick, correct=chk["correct"], passed=passed)
                fb.append((passed, chk["correct"]))
            if not key:
                L("teach_read", task=cur["task"], concepts=[c["concept"] for c in ss.checks])
            ss.check_feedback = fb
            ss.check_i = len(ss.checks)
            rerun_saved()
        if st.button(T("skip_teach"), key=f"skip_{ss.task_i}"):
            rest = [c["concept"] for c in ss.checks]
            ss.cur["skipped"] = rest
            L("skip_teach", task=cur["task"], concepts=rest, taught_before=0, n_planned=len(ss.checks))
            ss.check_i = len(ss.checks)
            rerun_saved()
        st.stop()

    # --- KBA scaffold: teach each concept, then an understanding check, before showing the solution
    if plan["condition"] == "K" and ss.check_i < len(ss.checks):
        chk = ss.checks[ss.check_i]
        st.markdown(T("before_show"))
        if len(ss.checks) > 1:
            st.caption(T("teach_progress", i=ss.check_i + 1, n=len(ss.checks)))
        show_primer(chk["concept"])
        rev = S.review_concepts(chk["concept"], cur["domain"], {c["concept"] for c in ss.checks})
        if rev:
            with st.expander(T("review_basics")):
                for c in rev:
                    show_primer(c)
        if chk["kind"] == "question":
            st.markdown(T("quick_check2") + "  \n" + C_question(chk["question"]))
            if chk.get("code"):
                st.code(chk["code"], language="python")
            st.markdown("  \n".join(f"**{o['label']}.** {C_question(o['text'])}" for o in chk["options"]))
        else:
            st.markdown(T("quick_check"))
            st.write(f"“{chk['primer_redacted']}”")
        if chk["kind"] == "question":
            pass
        elif chk["kind"] == "snippet":
            st.markdown(T("which_snippet"))
            for opt in chk["options"]:
                st.markdown(f"**{opt['label']}**")
                st.code(opt["code"], language="python")
        else:
            st.markdown(T("which_idea") + "  \n" + "  \n".join(f"**{o['label']}.** {o['text']}" for o in chk["options"]))
        with st.form(f"chk_{ss.task_i}_{ss.check_i}"):
            pick = st.radio(T("your_answer"), [o["label"] for o in chk["options"]], index=None, horizontal=True,
                            key=f"chkpick_{ss.task_i}_{ss.check_i}")
            ok = st.form_submit_button(T("submit_answer"))
        if ok and not pick:
            st.warning(T("pick_abc"))
        if ok and pick:
            passed = pick == chk["correct"]
            ss.check_results.append({"concept": chk["concept"], "pick": pick, "correct": chk["correct"], "pass": passed})
            if passed:
                S.write_back(ss.ukm, cur["domain"], chk["concept"])
            L("check", task=cur["task"], concept=chk["concept"], pick=pick, correct=chk["correct"], passed=passed)
            ss.check_feedback = (passed, chk["correct"])
            ss.check_i += 1
            rerun_saved()
        # version 6: the participant can skip the rest of the teaching for this task (logged as skip_teach)
        if S.VERSION >= 6 and st.button(T("skip_teach"), key=f"skip_{ss.task_i}_{ss.check_i}"):
            rest = [c["concept"] for c in ss.checks[ss.check_i:]]
            ss.cur["skipped"] = rest
            L("skip_teach", task=cur["task"], concepts=rest, taught_before=ss.check_i, n_planned=len(ss.checks))
            ss.check_i = len(ss.checks)
            rerun_saved()
        st.stop()

    if ss.get("check_feedback"):
        fb = ss.check_feedback if isinstance(ss.check_feedback, list) else [ss.check_feedback]
        for j, (passed, correct) in enumerate(fb, 1):
            msg = T("correct") if passed else T("not_quite", c=correct)
            (st.success if passed else st.warning)((f"{j}. " if len(fb) > 1 else "") + msg)
        ss.check_feedback = None

    # --- KBA escalate: tell the user which ideas may be new and let them choose the version
    if plan["condition"] == "K" and plan["action"] == "ESCALATE" and "escalate_choice" not in ss.cur:
        names = "、".join(C_concept(c, cur["domain"]) for c in plan["flag"]) if zh() else \
            ", ".join(C_concept(c, cur["domain"]) for c in plan["flag"])
        if cur["domain"] == "code" or S.VERSION >= 6:   # ask to be taught first (math too from version 6: no one-option choice)
            st.warning(T("esc_teach", names=names))
            opts = ["teach", "best", "simple"] if plan["alt_path"] else ["teach", "only"]
        elif plan["alt_path"]:
            st.warning(T("esc_alt", names=names))
            opts = ["best", "simple"]
        else:
            st.warning(T("esc_noalt", names=names))
            opts = ["only"]
        labels = {"best": T("opt_best"), "simple": T("opt_simple"), "only": T("opt_only"), "teach": T("opt_teach")}
        back = {v: k for k, v in labels.items()}
        with st.form(f"esc_{ss.task_i}"):
            choice_label = st.radio(T("which_want"), [labels[o] for o in opts], index=None)
            choice = back.get(choice_label)
            ok = st.form_submit_button(T("continue"))
        if ok and not choice:
            st.warning(T("choose_one"))
        if ok and choice:
            ss.cur["escalate_choice"] = choice
            if choice == "simple" and plan["alt_path"]:
                ss.shown_path = plan["alt_path"]
            if choice == "teach":
                chain = S.teach_chain(cur["task"], ss.shown_path, ss.ukm)
                ss.checks = [S.make_check(c, ss.pnum, cur["domain"], ss.lang) for c in chain]
                ss.check_i = 0
                ss.plan["scaffold"] = chain
            L("escalate_choice", task=cur["task"], choice=choice, shown_path=ss.shown_path,
              taught=ss.plan["scaffold"] if choice == "teach" else [])
            rerun_saved()
        st.stop()

    if plan["condition"] == "K" and plan["action"] == "SUBSTITUTE":
        st.markdown(T("sub_intro"))
    else:
        st.markdown(T("sol_intro"))
    # version 6, math: KBA derives the solution step by step when the method is new or was changed for the user
    # (SCAFFOLD, SUBSTITUTE, or the participant chose "teach me" / "simpler" after ESCALATE); otherwise it gives the
    # brief solution, as the standard assistant does, and a step-by-step derivation on request (logged ask_steps)
    steps_mode = (plan["condition"] == "K" and S.VERSION >= 6 and cur["domain"] == "math"
                  and (plan["action"] in ("SCAFFOLD", "SUBSTITUTE") or cur.get("escalate_choice") in ("teach", "simple")
                       or cur.get("asked_steps")))
    ss.cur["steps_shown"] = bool(steps_mode)
    if steps_mode:
        st.caption(T("steps_note"))
        show_steps(cur["task"], ss.shown_path)
    else:
        show_solution(cur["domain"], cur["task"], ss.shown_path)
        if plan["condition"] == "K" and S.VERSION >= 6 and cur["domain"] == "math":
            if st.button(T("ask_steps"), key=f"asksteps_{ss.task_i}"):
                ss.cur["asked_steps"] = True
                L("ask_steps", task=cur["task"], path=ss.shown_path, action=plan["action"])
                rerun_saved()
    if plan["condition"] == "A" and plan["explain"] and S.VERSION < 6:
        # version 6: the standard assistant gives its solution as it is (its comments or text explain the steps),
        # with no separate explanation of ideas, whoever the user is
        st.markdown(T("expl_head"))
        for c in plan["explain"]:
            show_primer(c)
    if plan["condition"] == "K" and S.VERSION >= 6:
        # version 6: KBA's help stays available on request, whatever it decided (logged as ask_explain / show_advanced)
        # the same short note as the standard assistant gives (its rule applied to the method shown), for the
        # ideas not already taught on this task; full explanations with example and steps on request
        taught = [c["concept"] for c in ss.checks[:ss.check_i] if c["concept"] not in cur.get("skipped", [])]
        note = []      # like the standard assistant, no separate explanation unless the participant asks for one
        ss.cur["note"] = note
        passed = [r["concept"] for r in ss.check_results if r["pass"]]
        req = S.on_request(cur["task"], ss.shown_path, exclude=passed)
        # offer the button only if pressing it shows something not already on the page
        more = any(S.has_more(c) for c in req["main"] + req["basics"]) or bool(set(req["main"] + req["basics"]) - set(note))
        if not cur.get("asked_explain"):
            if note:
                st.markdown(T("expl_head"))
                for c in note:
                    show_primer(c, full=False)
            only_basics = all(S._tier(c, cur["domain"]) == "intro" for c in req["main"])
            label = T("ask_more") if note else (T("ask_basics") if only_basics and passed else T("ask_explain"))
            if req["main"] and more and st.button(label, key=f"askx_{ss.task_i}"):
                ss.cur["asked_explain"] = req["main"] + req["basics"]
                L("ask_explain", task=cur["task"], path=ss.shown_path, concepts=ss.cur["asked_explain"],
                  action=plan["action"])
                rerun_saved()
        else:
            st.markdown(T("expl_head"))
            for c in req["main"]:
                show_primer(c)
            if req["basics"]:
                with st.expander(T("review_basics")):
                    for c in req["basics"]:
                        show_primer(c)
        best = S.best_path(cur["task"])
        if ss.shown_path != best:
            adv = [C_concept(c, cur["domain"]) for c in task["paths"][best]["footprint"] if S._tier(c, cur["domain"]) != "intro"]
            if not cur.get("asked_advanced"):
                if st.button(T("ask_advanced", names=("、" if zh() else ", ").join(adv)), key=f"askadv_{ss.task_i}"):
                    ss.cur["asked_advanced"] = best
                    L("show_advanced", task=cur["task"], path=best, action=plan["action"])
                    rerun_saved()
            else:
                st.markdown(T("adv_head"))
                show_solution(cur["domain"], cur["task"], best)     # as the standard assistant shows it: no notes
    elif plan["condition"] == "K" and plan["action"] == "SUBSTITUTE" and plan["alt_path"]:
        adv = [C_concept(c, cur["domain"]) for c in task["paths"][plan["alt_path"]]["footprint"]
               if S._tier(c, cur["domain"]) != "intro"]
        st.caption(T("sub_note", names=("、" if zh() else ", ").join(adv)))
    with st.form(f"rate_{ss.task_i}"):
        rating = st.radio(T("rate_code") if cur["domain"] == "code" else T("rate_math"), LIKERT5, index=None, horizontal=True)
        ok = st.form_submit_button(T("to_questions"))
    if ok and not rating:
        st.warning(T("need_rating"))
    if ok and rating:
        ss.cur.update(self_rating=rating, t_assistant_s=round(time.time() - ss.t_assist, 1))
        L("assist_done", task=cur["task"], shown_path=ss.shown_path, self_rating=rating, seconds=ss.cur["t_assistant_s"])
        ss.recaps[cur["k"]].append({"task": cur["task"], "domain": cur["domain"], "action": plan["action"],
                                    "path": ss.shown_path, "explain": ((list(plan["explain"]) if S.VERSION < 6 else [])
                                                + [c for c in plan["scaffold"] if c not in cur.get("skipped", [])]
                                                + list(cur.get("asked_explain", []))),
                                    "explain_short": [] if cur.get("asked_explain") else list(cur.get("note", [])),
                                    "asked_explain": bool(cur.get("asked_explain")), "advanced": cur.get("asked_advanced"),
                                    "steps": bool(cur.get("steps_shown")),
                                    "checks": list(ss.check_results), "escalate_choice": cur.get("escalate_choice")})
        ss.t_tests = time.time()
        go("tests")

elif ss.step == "tests":
    cur, task = ss.cur, S.ITEMS["tasks"][ss.cur["task"]]
    path = task["paths"][ss.shown_path]
    is_code = cur["domain"] == "code"
    st.caption(T("tests_caption", i=ss.task_i + 1, n=len(ss.task_queue)))
    if is_code:
        st.markdown(T("task_code", prompt=C_prompt(cur["task"]), entry=task["entry"]))
        st.code(code_of(cur["task"], ss.shown_path), language="python")
        st.markdown(T("code_own"))
    else:
        st.markdown(T("math_own"))
    with st.form(f"tests_{ss.task_i}"):
        qa = []
        for k, q in enumerate(path["questions"]):
            qa.append(st.text_input(f"Q{k + 1}. {C_question(q['question'])}", key=f"q_{ss.task_i}_{k}"))
        mc_pick = None
        if path.get("mc"):
            mc = path["mc"]
            mc_lab = {f"{o['label']}. {C_question(o['text'])}": o["label"] for o in mc["options"]}
            mc_pick = mc_lab.get(st.radio(f"Q{len(qa) + 1}. {C_question(mc['question'])}", list(mc_lab), index=None,
                                          key=f"mc_{ss.task_i}"))
        fraw = focus_field(f"tests_{ss.task_i}")
        ok = st.form_submit_button(T("submit"))
    if ok and path.get("mc") and not mc_pick:
        st.warning(T("need_mc"))
    elif ok:
        corr = [S.grade(a, q["answer"]) for a, q in zip(qa, path["questions"])]
        mc_ok = (mc_pick == path["mc"]["answer"]) if mc_pick else None
        items = corr + ([mc_ok] if mc_ok is not None else [])
        tot = read_focus(fraw)
        prev = ss.get("focus_prev", {"away_n": 0, "away_s": 0.0})
        foc = ({"away_n": tot["away_n"] - prev["away_n"], "away_s": round(tot["away_s"] - prev["away_s"], 1)}
               if tot["away_n"] is not None else tot)
        if tot["away_n"] is not None:
            ss.focus_prev = tot
        row = {"version": S.VERSION, "pnum": ss.pnum, "lang": ss.lang, "block": cur["block"], "condition": cur["condition"],
               "assistant": cur["assistant"], "domain": cur["domain"], "task": cur["task"],
               "action": ss.plan["action"], "path": ss.shown_path, "best_path": S.best_path(cur["task"]),
               "n_scaffold": len(ss.checks),
               "check_pass": (sum(r["pass"] for r in ss.check_results) / len(ss.check_results)) if ss.check_results else "",
               "escalate_choice": cur.get("escalate_choice") or "",
               "self_rating": cur.get("self_rating"), "q1_correct": int(corr[0]), "q2_correct": int(corr[1]),
               "mc_correct": "" if mc_ok is None else int(mc_ok),
               "q_score": round(sum(items) / len(items), 4),
               "t_assistant_s": cur.get("t_assistant_s"), "t_tests_s": round(time.time() - ss.t_tests, 1),
               "away_n": foc["away_n"], "away_s": foc["away_s"], "via_link": int(bool(ss.get("via_link")))}
        S.save_task_row(row)
        L("tests", task=cur["task"], answers=qa, correct=corr, mc_pick=mc_pick, mc_correct=mc_ok, focus=foc, focus_total=tot,
          seconds=row["t_tests_s"], escalate_choice=cur.get("escalate_choice"))
        ss.task_i += 1
        go("task_intro")

# ------------------------------------------------------------------ 5. final questions
elif ss.step == "final":
    st.title(T("final_title"))
    shown = {1: T("assistant", k=1), 2: T("assistant", k=2)}
    st.caption(T("review_caption"))
    for k in (1, 2):
        with st.expander(T("review", n=shown[k])):
            for i, r in enumerate(ss.recaps.get(k, []), 1):
                st.markdown(T("rv_task", i=i, prompt=C_prompt(r["task"])))
                key = "rv_" + r["action"]
                if S.VERSION >= 6 and r["action"] in ("EXPLAIN", "ALLOW"):
                    key = "rv_short" if r.get("explain_short") else "rv_ALLOW"
                st.markdown(T(key))
                if S.VERSION >= 6 and r["action"] not in ("EXPLAIN", "ALLOW") and r.get("explain_short"):
                    st.caption(T("rv_note"))
                for c in r["checks"]:
                    st.caption(T("rv_check", res=T("rv_right") if c["pass"] else T("rv_wrong")))
                if r.get("asked_explain"):
                    st.caption(T("rv_asked"))
                if r.get("steps"):
                    show_steps(r["task"], r["path"])
                else:
                    show_solution(r["domain"], r["task"], r["path"])
                for c in r.get("explain_short", []):
                    show_primer(c, full=False)
                for c in r["explain"]:
                    show_primer(c)
                if r.get("advanced"):
                    st.caption(T("rv_advanced"))
                    show_solution(r["domain"], r["task"], r["advanced"])
    with st.form("final"):
        out = {}
        for k in (1, 2):
            n = shown[k]
            key = f"Assistant {k}"           # logged under the English name, which maps back to the condition
            st.markdown(f"**{n}** {T('scale7')}")
            out[f"{key}|control"] = st.radio(T("q_control", n=n), LIKERT7, index=None, horizontal=True, key=f"c{k}")
            out[f"{key}|fit"] = st.radio(T("q_fit", n=n), LIKERT7, index=None, horizontal=True, key=f"f{k}")
            out[f"{key}|effort"] = st.radio(T("q_effort", n=n), LIKERT7, index=None, horizontal=True, key=f"e{k}")
        pref_labels = {"Assistant 1": shown[1], "Assistant 2": shown[2], "No preference": T("no_pref")}
        pref_back = {v: k for k, v in pref_labels.items()}
        out["prefer"] = pref_back.get(st.radio(T("q_prefer"), list(pref_labels.values()), index=None))
        out["why"] = st.text_area(T("q_why"))
        other_back = {T("no"): "No", T("yes"): "Yes"}
        out["other_ai"] = other_back.get(st.radio(T("q_other"), list(other_back), index=None))
        fraw = focus_field("final")
        ok = st.form_submit_button(T("finish"))
    if ok:
        missing = [k for k, v in out.items() if v is None and k != "why"]
        if missing:
            st.warning(T("need_all"))
        else:
            L("final", answers=out, ukm_end=S.snapshot(ss.ukm), focus_total=read_focus(fraw))
            if ss.get("nick"):
                S.resume_save(ss.nick, ss.pnum, ss.lang, finished=True)
            with st.spinner("Saving ... / 正在保存 ..."):
                S.flush_uploads()
            go("done")

elif ss.step == "done":
    st.title(T("done_title"))
    st.success(T("done_body"))
    st.caption(T("saved_as", p=ss.pnum))
