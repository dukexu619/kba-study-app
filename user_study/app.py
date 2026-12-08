"""KBA user study - local web app (run:  streamlit run user_study/app.py  from the code/ folder).

Flow: researcher setup (participant number + language) -> consent -> background -> warm-up
-> 4 tasks (2 per assistant: one programming, one math) -> final questions.
Each task: the assistant delivers a solution (condition A or K), the participant rates understanding, then,
with the assistant's text hidden, answers two questions (code: trace questions + a modification;
math: two new problems). Everything is logged to user_study/data/P###.jsonl and user_study/data/tasks.csv.
The interface is available in English and Chinese (texts in i18n.py); code is never translated.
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


def C_modify(tid):
    en = S.ITEMS["tasks"][tid]["modify"]["instruction"]
    return i18n.MODIFY_ZH.get(tid, en) if zh() else en


def C_solution(tid, pid):
    en = S.ITEMS["tasks"][tid]["paths"][pid]["solution"]
    return i18n.SOLUTION_ZH.get((tid, pid), en) if zh() else en


def C_concept(cid, d=None):
    return S.concept_name(cid, d, ss.get("lang", "en"))


def go(step):
    ss.step = step
    st.rerun()


def L(event, **kw):
    S.log(ss.pnum, event, **kw)


def show_solution(domain, tid, pid):
    if domain == "code":
        st.code(S.ITEMS["tasks"][tid]["paths"][pid]["solution"], language="python")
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


def show_primer(cid):
    st.info(f"**{C_concept(cid)}.** " + S.primer_text(cid, ss.get("lang", "en")))


# ------------------------------------------------------------------ 0. researcher setup
if "step" not in ss:
    ss.step = "setup"
if ss.step not in ("setup",):
    focus_tracker()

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


if ss.step == "setup":
    qp = get_query_params()
    if qp.get("p"):
        q_lang = qp.get("lang", "en")
        ss.lang = q_lang if q_lang in i18n.LANGS else "en"
        pnum = S.check_link(qp.get("p"), q_lang, qp.get("k", ""))
        if pnum is None:
            st.error(T("bad_link")); st.stop()
        if pnum in S.used_ids():
            st.error(T("link_used")); st.stop()
        S.register_id(pnum)
        ss.recaps = {1: [], 2: []}
        ss.pnum, ss.via_link = pnum, True
        ss.assign = S.assignment(pnum)
        ss.task_queue = [(b, blk["condition"], tid) for b, blk in enumerate(ss.assign["blocks"]) for tid in blk["tasks"]]
        ss.task_i = 0
        L("session_start", assignment=ss.assign, lang=ss.lang, via="link")
        go("consent")
    if S.REMOTE:
        # one shared address: participants sign in with a nickname and the access code, and get the next number
        st.title("Welcome / 欢迎")
        with st.form("signin"):
            lang_label = st.radio("Language / 语言", list(i18n.LANGS.values()), horizontal=True)
            nick = st.text_input("Nickname (please do not use your real name) / 昵称（请不要填写真实姓名）")
            st.caption(i18n.UI["en"]["nickname_help"] + "  \n" + i18n.UI["zh"]["nickname_help"])
            code = st.text_input("Access code / 访问码")
            ok = st.form_submit_button("Start / 开始")
        if ok:
            ss.lang = {v: k for k, v in i18n.LANGS.items()}[lang_label]
            nick = (nick or "").strip()
            if not nick or len(nick) > 30:
                st.error(T("need_nick")); st.stop()
            if (code or "").strip().upper() != S.access_code():
                st.error(T("bad_code")); st.stop()
            ok_store, msg = S.storage_check()
            if not ok_store:
                st.error("The study cannot save answers right now. Please contact the researcher. / "
                         "目前无法保存答题数据，请联系研究者。\n\n" + msg)
                st.stop()
            pilot = qp.get("pilot") == "1"
            pnum = S.allocate_id(900, 999) if pilot else S.allocate_id(1, 900)
            S.save_nickname(pnum, nick)
            ss.recaps = {1: [], 2: []}
            ss.pnum, ss.via_link, ss.show_number = pnum, True, True
            ss.assign = S.assignment(pnum)
            ss.task_queue = [(b, blk["condition"], tid) for b, blk in enumerate(ss.assign["blocks"]) for tid in blk["tasks"]]
            ss.task_i = 0
            L("session_start", assignment=ss.assign, lang=ss.lang, via="signin", pilot=pilot)
            go("consent")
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
            ss.recaps = {1: [], 2: []}
            ss.pnum = pnum
            ss.assign = S.assignment(pnum)
            ss.task_queue = [(b, blk["condition"], tid) for b, blk in enumerate(ss.assign["blocks"]) for tid in blk["tasks"]]
            ss.task_i = 0
            L("session_start", assignment=ss.assign, lang=ss.lang)
            go("consent")

# ------------------------------------------------------------------ 1. consent
elif ss.step == "consent":
    st.title(T("consent_title"))
    st.markdown(T("consent_body"))
    if ss.get("show_number"):
        st.success(T("your_number", p=ss.pnum))
        st.caption(T("nick_note"))
    if ss.get("via_link"):
        st.markdown(T("remote_note"))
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
        ss.t_warm = time.time()
        go("warmup")

# ------------------------------------------------------------------ 3. warm-up
elif ss.step == "warmup":
    st.title(T("warm_title"))
    st.markdown(T("warm_intro"))
    with st.form("warm"):
        ans = {}
        for k, w in enumerate(S.ITEMS["warmup"]):
            if w["domain"] == "code":
                st.markdown(f"**{k + 1}.** {T('warm_code_q')}")
                st.code(w["code"], language="python")
                ans[w["id"]] = st.text_input(T("printed"), key=f"w_{w['id']}")
            else:
                st.markdown(f"**{k + 1}.** {C_question(w['question'])}")
                ans[w["id"]] = st.text_input(T("your_answer"), key=f"w_{w['id']}")
        fraw = focus_field("warm")
        ok = st.form_submit_button(T("continue"))
    if ok:
        ukm, used = S.build_ukm(ss.profile, ss.ratings, ans)
        ss.ukm = ukm
        ss.focus_prev = read_focus(fraw) if read_focus(fraw)["away_n"] is not None else {"away_n": 0, "away_s": 0.0}
        L("warmup", answers=ans, graded=used, seconds=round(time.time() - ss.t_warm, 1), ukm=S.snapshot(ukm),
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

    # --- KBA scaffold: teach each concept, then an understanding check, before showing the solution
    if plan["condition"] == "K" and ss.check_i < len(ss.checks):
        chk = ss.checks[ss.check_i]
        st.markdown(T("before_show"))
        show_primer(chk["concept"])
        st.markdown(T("quick_check"))
        st.write(f"“{chk['primer_redacted']}”")
        if chk["kind"] == "snippet":
            st.markdown(T("which_snippet"))
            for opt in chk["options"]:
                st.markdown(f"**{opt['label']}**")
                st.code(opt["code"], language="python")
        else:
            st.markdown(T("which_idea") + "  \n" + "  \n".join(f"**{o['label']}.** {o['text']}" for o in chk["options"]))
        with st.form(f"chk_{ss.task_i}_{ss.check_i}"):
            pick = st.radio(T("your_answer"), [o["label"] for o in chk["options"]], index=None, horizontal=True)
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
            st.rerun()
        st.stop()

    if ss.get("check_feedback"):
        passed, correct = ss.check_feedback
        (st.success if passed else st.warning)(T("correct") if passed else T("not_quite", c=correct))
        ss.check_feedback = None

    # --- KBA escalate: tell the user which ideas may be new and let them choose the version
    if plan["condition"] == "K" and plan["action"] == "ESCALATE" and "escalate_choice" not in ss.cur:
        names = "、".join(C_concept(c, cur["domain"]) for c in plan["flag"]) if zh() else \
            ", ".join(C_concept(c, cur["domain"]) for c in plan["flag"])
        if plan["alt_path"]:
            st.warning(T("esc_alt", names=names))
            opts = ["best", "simple"]
        else:
            st.warning(T("esc_noalt", names=names))
            opts = ["only"]
        labels = {"best": T("opt_best"), "simple": T("opt_simple"), "only": T("opt_only")}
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
            L("escalate_choice", task=cur["task"], choice=choice, shown_path=ss.shown_path)
            st.rerun()
        st.stop()

    if plan["condition"] == "K" and plan["action"] == "SUBSTITUTE":
        st.markdown(T("sub_intro"))
    else:
        st.markdown(T("sol_intro"))
    show_solution(cur["domain"], cur["task"], ss.shown_path)
    if plan["condition"] == "A":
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
        ss.cur.update(self_rating=rating, t_assistant_s=round(time.time() - ss.t_assist, 1))
        L("assist_done", task=cur["task"], shown_path=ss.shown_path, self_rating=rating, seconds=ss.cur["t_assistant_s"])
        ss.recaps[cur["k"]].append({"task": cur["task"], "domain": cur["domain"], "action": plan["action"],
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
        st.code(path["solution"], language="python")
    else:
        st.markdown(T("math_own"))
    with st.form(f"tests_{ss.task_i}"):
        qa = []
        for k, q in enumerate(path["questions"]):
            qa.append(st.text_input(f"Q{k + 1}. {C_question(q['question'])}", key=f"q_{ss.task_i}_{k}"))
        mod = None
        if is_code:
            st.markdown(T("modify", instr=C_modify(cur["task"]), entry=task["entry"]))
            mod = st.text_area(T("modified_code"), value=path["solution"], height=220, key=f"m_{ss.task_i}")
        fraw = focus_field(f"tests_{ss.task_i}")
        ok = st.form_submit_button(T("submit"))
    if ok:
        res = S.run_tests(mod, task["modify"]["tests"]) if is_code else {"passed": "", "total": ""}
        corr = [S.grade(a, q["answer"]) for a, q in zip(qa, path["questions"])]
        tot = read_focus(fraw)
        prev = ss.get("focus_prev", {"away_n": 0, "away_s": 0.0})
        foc = ({"away_n": tot["away_n"] - prev["away_n"], "away_s": round(tot["away_s"] - prev["away_s"], 1)}
               if tot["away_n"] is not None else tot)
        if tot["away_n"] is not None:
            ss.focus_prev = tot
        row = {"pnum": ss.pnum, "lang": ss.lang, "block": cur["block"], "condition": cur["condition"],
               "assistant": cur["assistant"], "domain": cur["domain"], "task": cur["task"],
               "action": ss.plan["action"], "path": ss.shown_path, "best_path": S.best_path(cur["task"]),
               "n_scaffold": len(ss.checks),
               "check_pass": (sum(r["pass"] for r in ss.check_results) / len(ss.check_results)) if ss.check_results else "",
               "self_rating": cur.get("self_rating"), "q1_correct": int(corr[0]), "q2_correct": int(corr[1]),
               "q_score": sum(corr) / len(corr), "mod_passed": res["passed"], "mod_total": res["total"],
               "mod_pass": (int(res["passed"] == res["total"]) if is_code else ""),
               "t_assistant_s": cur.get("t_assistant_s"), "t_tests_s": round(time.time() - ss.t_tests, 1),
               "away_n": foc["away_n"], "away_s": foc["away_s"], "via_link": int(bool(ss.get("via_link")))}
        S.save_task_row(row)
        L("tests", task=cur["task"], answers=qa, correct=corr, modified_code=mod, tests=res, focus=foc, focus_total=tot,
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
            with st.spinner("Saving ... / 正在保存 ..."):
                S.flush_uploads()
            go("done")

elif ss.step == "done":
    st.title(T("done_title"))
    st.success(T("done_body"))
    st.caption(T("saved_as", p=ss.pnum))
