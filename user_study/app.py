"""KBA user study - web app (run:  streamlit run user_study/app.py  from the code/ folder).

Flow: sign-in (or researcher setup) -> consent -> background -> warm-up
-> 8 tasks (version 4: per assistant, an easy and a hard task in programming and in math) -> re-test -> final questions.
Version 4: no free text; a nickname (stored apart from the answers) unless COLLECT_NICKNAME = 0; the explanations under a solution are folded and opening
them is logged; KBA's "teach me first" option also works for math.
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
    p = S.ITEMS["tasks"][tid]["paths"][pid]
    return (p.get("solution_zh") or i18n.SOLUTION_ZH.get((tid, pid), p["solution"])) if zh() else p["solution"]


def C_concept(cid, d=None):
    return S.concept_name(cid, d, ss.get("lang", "en"))


RESUME_KEYS = ["step", "lang", "pnum", "via_link", "show_number", "assign", "task_queue", "task_i", "recaps",
               "profile", "years", "ratings", "cur", "plan", "checks", "check_i", "check_results", "shown_path",
               "switched", "switch_k", "t_warm", "t_assist", "t_tests", "nick", "pilot",
               "math_level", "tier", "warm_graded", "opened", "open_now", "retest_items", "t_retest"]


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


def show_primer(cid):
    st.info(f"**{C_concept(cid)}**{'：' if zh() else '. '}" + S.primer_text(cid, ss.get("lang", "en")))
    pr = S.ITEMS["primers"].get(cid, {})
    ex = pr.get("example")
    if ex:
        ex = i18n.EXAMPLE_ZH.get(cid, ex) if zh() else ex
        st.caption(T("example"))
        if pr.get("kind") == "math":
            st.markdown(ex)
        else:
            st.code(ex, language="python")
        steps = i18n.STEPS_ZH.get(cid) if zh() else pr.get("steps")
        if steps:
            st.markdown(T("step_by_step") + "\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(steps, 1)))
        links = [f"[{l['title']}]({l['url']})" for l in pr.get("links", {}).get(ss.get("lang", "en"), [])]
        if pr.get("kind") != "math":
            links.append(f"[{T('tutor')}]({tutor_url(ex)})")
        if links:
            st.caption(T("more_help") + " · ".join(links))


def close_open_explanations():
    now = time.time()
    for cid, t0 in list(ss.get("open_now", {}).items()):
        ss.opened[cid] = round(ss.opened.get(cid, 0.0) + now - t0, 1)
    ss.open_now = {}


def explain_library(cur, concepts):
    """Version 4: the explanations of the ideas a solution uses, folded; the participant opens the ones they want.
    Opening and closing are logged with times (both assistants offer the same explanations for the same solution)."""
    if not concepts:
        return
    st.markdown(T("lib_head"))
    for cid in concepts:
        is_open = cid in ss.get("open_now", {})
        name = C_concept(cid, cur["domain"])
        if st.button(T("hide_expl" if is_open else "open_expl", name=name), key=f"lib_{ss.task_i}_{cid}"):
            now = time.time()
            if is_open:
                t0 = ss.open_now.pop(cid)
                ss.opened[cid] = round(ss.opened.get(cid, 0.0) + now - t0, 1)
                L("explain_close", task=cur["task"], concept=cid, seconds=round(now - t0, 1))
            else:
                ss.open_now[cid] = now
                ss.opened.setdefault(cid, 0.0)
                L("explain_open", task=cur["task"], concept=cid, since_start=round(now - ss.t_assist, 1))
            rerun_saved()
        if is_open:
            with st.container(border=True):
                show_primer(cid)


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
        if state:
            resume_or_init(pnum, q_lang, "link")
        if pnum in S.used_ids():
            st.error(T("link_used")); st.stop()
        S.register_id(pnum)
        init_session(pnum, ss.lang, "link")
    if S.REMOTE:
        # one shared address: participants sign in with a nickname and the access code, and get the next number
        st.title("Welcome / 欢迎")
        offer = ss.get("resume_offer") if S.COLLECT_NICKNAME else None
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
            if S.COLLECT_NICKNAME:
                nick_in = st.text_input("Nickname (please do not use your real name) / 昵称（请不要填写真实姓名）",
                                        value=ss.get("nick_typed", ""))
                st.caption(i18n.UI["en"]["nickname_help"] + "  \n" + i18n.UI["zh"]["nickname_help"])
            else:
                nick_in = None
                st.caption(i18n.UI["en"]["signin_body"] + "  \n" + i18n.UI["zh"]["signin_body"])
            code = st.text_input("Access code / 访问码", value=ss.get("code_typed", ""))
            ok = st.form_submit_button("Start / 开始")
        if ok or ss.get("force_new"):
            if ok:
                ss.lang = {v: k for k, v in i18n.LANGS.items()}[lang_label]
                ss.code_typed = (code or "").strip()
                ss.nick_typed = (nick_in or "").strip()
            code = ss.get("code_typed", "")
            nick = ss.get("nick_typed", "") if S.COLLECT_NICKNAME else None
            if S.COLLECT_NICKNAME and (not nick or len(nick) > 30):
                st.error(T("need_nick")); st.stop()
            if code.upper() != S.access_code():
                st.error(T("bad_code")); st.stop()
            ok_store, msg = S.storage_check()
            if not ok_store:
                st.error("The study cannot save answers right now. Please contact the researcher. / "
                         "目前无法保存答题数据，请联系研究者。\n\n" + msg)
                st.stop()
            pilot = qp.get("pilot") == "1"
            if not ss.get("force_new") and nick:
                rec = S.resume_lookup(nick)
                if rec and not rec.get("finished") and time.time() - rec.get("t", 0) < 48 * 3600 \
                        and (int(rec["pnum"]) >= 900) == pilot:
                    ss.resume_offer = {**rec, "nick": nick, "pilot": pilot, "lang_now": ss.lang}
                    st.rerun()
            ss.force_new = False
            with st.spinner("..."):
                pnum = S.allocate_id(900, 999) if pilot else S.allocate_id(1, 900)
                if nick:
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
        st.caption(T("nick_note") if ss.get("nick") else T("keep_link"))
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
        years_local = st.selectbox(T("bg_years"), T("years"))
        math_local = st.selectbox(T("bg_math"), T("math_levels"))
        st.markdown(T("bg_rate"))
        ratings = {cid: st.radio(i18n.SELF_RATED_ZH.get(cid, label) if zh() else label, LIKERT5, index=2,
                                 horizontal=True, key=f"r_{cid}") for label, cid, _ in S.SELF_RATED}
        ok = st.form_submit_button(T("continue"))
    if ok:
        years = i18n.UI["en"]["years"][T("years").index(years_local)]
        math_level = S.MATH_LEVELS[T("math_levels").index(math_local)]
        profile = S.structured_profile(years, ratings, math_level)       # no free text (version 4)
        ss.profile, ss.years, ss.ratings, ss.math_level, ss.tier = profile, years, ratings, math_level, S.tier_of(years)
        L("background", profile=profile, years=years, math_level=math_level, tier=ss.tier, ratings=ratings)
        if S.is_expert(years):                 # version 4: the dynamic-programming tier (1 year of Python or more)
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
        ukm, used = S.build_ukm(ss.profile, ss.ratings, ans, expert=S.is_expert(ss.get("years", "")))
        ss.ukm, ss.warm_graded = ukm, used
        ss.focus_prev = read_focus(fraw) if read_focus(fraw)["away_n"] is not None else {"away_n": 0, "away_s": 0.0}
        L("warmup", answers=ans, dont_know=[i for i, v in dk.items() if v], graded=used, seconds=round(time.time() - ss.t_warm, 1), ukm=S.snapshot(ukm),
          focus=read_focus(fraw))
        go("howto")

elif ss.step == "howto":
    st.title(T("how_title"))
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
        go("retest" if S.ITEMS.get("retest") else "final")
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
    ss.opened, ss.open_now = {}, {}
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
        st.stop()

    if ss.get("check_feedback"):
        passed, correct = ss.check_feedback
        (st.success if passed else st.warning)(T("correct") if passed else T("not_quite", c=correct))
        ss.check_feedback = None

    # --- KBA escalate: tell the user which ideas may be new and let them choose the version
    if plan["condition"] == "K" and plan["action"] == "ESCALATE" and "escalate_choice" not in ss.cur:
        names = "、".join(C_concept(c, cur["domain"]) for c in plan["flag"]) if zh() else \
            ", ".join(C_concept(c, cur["domain"]) for c in plan["flag"])
        if cur["domain"] == "code" or S.VERSION >= 4:   # the participant can ask to be taught first (math too from v4)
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
    elif plan["condition"] == "K" and plan["action"] == "ALLOW" and S.VERSION >= 4:
        st.markdown(T("k_allow"))
    else:
        st.markdown(T("sol_intro"))
    show_solution(cur["domain"], cur["task"], ss.shown_path)
    if S.VERSION >= 4:
        explain_library(cur, S.library(cur["task"], ss.shown_path))
    elif plan["condition"] == "A":
        st.markdown(T("expl_head"))
        for c in plan["explain"]:
            show_primer(c)
    if plan["condition"] == "K" and plan["action"] == "SUBSTITUTE" and plan["alt_path"]:
        adv = [C_concept(c, cur["domain"]) for c in task["paths"][plan["alt_path"]]["footprint"]
               if S._tier(c, cur["domain"]) != "intro"]
        st.caption(T("sub_note", names=("、" if zh() else ", ").join(adv)))
    with st.form(f"rate_{ss.task_i}"):
        rating = st.radio(T("rate_code") if cur["domain"] == "code" else T("rate_math"), LIKERT5, index=None, horizontal=True)
        ok = st.form_submit_button(T("to_questions"))
    if ok and not rating:
        st.warning(T("need_rating"))
    if ok and rating:
        close_open_explanations()
        ss.cur.update(self_rating=rating, t_assistant_s=round(time.time() - ss.t_assist, 1))
        L("assist_done", task=cur["task"], shown_path=ss.shown_path, self_rating=rating, seconds=ss.cur["t_assistant_s"])
        ss.recaps[cur["k"]].append({"task": cur["task"], "domain": cur["domain"], "action": plan["action"],
                                    "condition": plan["condition"], "taught": list(plan["scaffold"]),
                                    "offered": S.library(cur["task"], ss.shown_path), "opened": sorted(ss.get("opened", {})),
                                    "path": ss.shown_path, "explain": list(plan["explain"]) + list(plan["scaffold"]),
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
    shown_q = path["questions"][:task.get("n_show") or len(path["questions"])]
    with st.form(f"tests_{ss.task_i}"):
        qa = []
        for k, q in enumerate(shown_q):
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
        corr = [S.grade(a, q["answer"]) for a, q in zip(qa, shown_q)]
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
               "self_rating": cur.get("self_rating"), "q1_correct": int(corr[0]),
               "q2_correct": int(corr[1]) if len(corr) > 1 else "",
               "mc_correct": "" if mc_ok is None else int(mc_ok),
               "q_score": round(sum(items) / len(items), 4),
               "t_assistant_s": cur.get("t_assistant_s"), "t_tests_s": round(time.time() - ss.t_tests, 1),
               "away_n": foc["away_n"], "away_s": foc["away_s"], "via_link": int(bool(ss.get("via_link"))),
               "difficulty": task.get("difficulty", ""), "tier": ss.get("tier", ""),
               "n_offered": len(S.library(cur["task"], ss.shown_path)) if S.VERSION >= 4 else "",
               "n_opened": len(ss.get("opened", {})) if S.VERSION >= 4 else "",
               "opened": ";".join(sorted(ss.get("opened", {}))),
               "t_open_s": round(sum(ss.get("opened", {}).values()), 1) if S.VERSION >= 4 else ""}
        S.save_task_row(row)
        L("tests", task=cur["task"], answers=qa, correct=corr, mc_pick=mc_pick, mc_correct=mc_ok, focus=foc, focus_total=tot,
          seconds=row["t_tests_s"], escalate_choice=cur.get("escalate_choice"))
        ss.task_i += 1
        go("task_intro")

# ------------------------------------------------------------------ 5. re-test (version 4)
elif ss.step == "retest":
    if ss.get("retest_items") is None:
        taught, shown = {"A": [], "K": []}, {"A": [], "K": []}
        for recs in ss.recaps.values():
            for r in recs:
                c = r.get("condition", "A")
                taught[c] += r.get("taught", [])
                shown[c] += r.get("offered", [])
        ss.retest_items = S.retest_items(ss.get("warm_graded", []), taught, shown)
        ss.t_retest = time.time()
        L("retest_plan", items=[w["id"] for w in ss.retest_items], concepts=[w["concept"] for w in ss.retest_items],
          taught=taught, offered=shown)
        if not ss.retest_items:
            go("final")
        rerun_saved()
    st.title(T("retest_title"))
    st.markdown(T("retest_intro"))
    with st.form("retest"):
        ans, dk = {}, {}
        for k, w in enumerate(ss.retest_items):
            if w["domain"] == "code":
                st.markdown(f"**{k + 1}.** {T('warm_code_q')}")
                st.code(w["code"], language="python")
                ans[w["id"]] = st.text_input(T("printed"), key=f"rt_{w['id']}")
            else:
                st.markdown(f"**{k + 1}.** {C_question(w['question'])}")
                ans[w["id"]] = st.text_input(T("your_answer"), key=f"rt_{w['id']}")
            dk[w["id"]] = st.checkbox(T("dont_know"), key=f"rtdk_{w['id']}")
        ok = st.form_submit_button(T("continue"))
    if ok:
        ans = {i: ("" if dk[i] else a) for i, a in ans.items()}
        graded = [{"id": w["id"], "concept": w["concept"], "correct": S.grade(ans[w["id"]], w["answer"])} for w in ss.retest_items]
        L("retest", answers=ans, dont_know=[i for i, v in dk.items() if v], graded=graded,
          seconds=round(time.time() - ss.t_retest, 1))
        go("final")

# ------------------------------------------------------------------ 6. final questions
elif ss.step == "final":
    st.title(T("final_title"))
    shown = {1: T("assistant", k=1), 2: T("assistant", k=2)}
    st.caption(T("review_caption"))
    for k in (1, 2):
        with st.expander(T("review", n=shown[k])):
            for i, r in enumerate(ss.recaps.get(k, []), 1):
                st.markdown(T("rv_task", i=i, prompt=C_prompt(r["task"])))
                st.markdown(T("rv_" + r["action"]))
                for c in r["checks"]:
                    st.caption(T("rv_check", res=T("rv_right") if c["pass"] else T("rv_wrong")))
                show_solution(r["domain"], r["task"], r["path"])
                for c in r["explain"]:
                    show_primer(c)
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
        if S.VERSION < 4:                    # version 4: no free text (anonymous study)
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
