"""Chinese / English text for the user study.

UI strings live in UI[lang][key]. Study content (task prompts, questions, explanations, math solutions)
is stored in English in study_items.json; the Chinese versions are here, keyed by the English text or by id,
so study_items.json can be rebuilt without losing the translations. Code itself is never translated.
"""

LANGS = {"en": "English", "zh": "中文"}

UI = {
 "en": {
  "page_title": "Coding and math with an AI assistant",
  "setup_title": "Researcher setup",
  "setup_caption": "Fill this in before the participant sits down.",
  "pnum": "Participant number",
  "lang": "Language for this participant",
  "start": "Start session",
  "exists": "P{p:03d} already has data. Use a new number (or move the old file).",
  "consent_title": "Working with an AI assistant",
  "consent_body": ("In this session (about 30-40 minutes) you will work through four small tasks (two Python, two math) "
                   "with the help of two different AI assistants. After each task you will answer a few questions "
                   "**without** the assistant. We record your answers and how long each step takes. We do not ask for "
                   "your real name; your answers are linked only to a participant number.\n\n"
                   "There are no right or wrong ways to use the assistants. Please do not use any other tools "
                   "(other AI, search engines, a calculator, or running code yourself) during the session."),
  "agree": "I have read the information above and agree to take part. I know I can stop at any time.",
  "continue": "Continue",
  "need_agree": "Please tick the box to continue, or tell the researcher if you prefer not to take part.",
  "bg_title": "About you",
  "bg_profile": "In one or two sentences, describe your background in programming and math "
                "(e.g. what you studied, how long you have used Python, what you use it for).",
  "bg_years": "How long have you been programming in Python?",
  "years": ["I have never programmed", "less than 6 months", "6-12 months", "1-3 years", "more than 3 years"],
  "bg_rate": ("**How familiar are you with each of these?**  \n1 = never learned it, 2 = only heard of it, 3 = have seen or tried it, "
              "4 = can use it with a little help, 5 = use it confidently on my own.  \nIf you have never programmed, choose 1 for the Python items."),
  "warm_title": "Warm-up",
  "warm_intro": ("This helps the assistants know where you stand; it is not a test of you. For code, type what it prints; "
                 "for math, type a number (fractions like 3/2 are fine). If you do not know, tick **I don't know** and move on: "
                 "that is useful information too. The last math questions are hard on purpose; most people do not know them. "
                 "Please do not use a calculator or run code."),
  "dont_know": "I don't know",
  "warm_code_q": "What does this code print?",
  "printed": "Printed output",
  "your_answer": "Your answer",
  "task_n": "Task {i} of {n}",
  "assistant": "Assistant {k}",
  "task_code": "**Task:** {prompt}  \nFunction name: `{entry}`",
  "task_math": "**Problem:** {prompt}",
  "before_show": "Before I show you the solution, here is an idea it relies on:",
  "before_show_n": "Before I show you the solution, here are the {n} ideas it relies on, most basic first:",
  "to_solution": "Show me the solution",
  "quick_check": "**Quick check.** The explanation again, with the name of the idea hidden:",
  "quick_check2": "**Quick check** (to see whether the explanation was clear):",
  "example": "Example:",
  "teach_progress": "Explanation {i} of {n}",
  "step_by_step": "Step by step:",
  "more_help": "Further reading: ",
  "tutor": "Run this example step by step in Python Tutor (opens a new tab)",
  "review_basics": "Want to review the more basic ideas this builds on first?",
  "skip_teach": "I already know this: skip to the solution",
  "ask_steps": "Show me the derivation step by step",
  "steps_note": "Step-by-step derivation:",
  "ask_explain": "Explain the ideas this solution uses",
  "ask_more": "Explain in more detail (with an example, step by step)",
  "ask_basics": "Review the basic ideas it uses",
  "rv_short": "Showed the solution with a short note on its key idea.",
  "rv_note": "With a short note on its key idea.",
  "ask_advanced": "Also show me the more advanced method (uses {names})",
  "adv_head": "**The more advanced method:**",
  "rv_asked": "You asked for an explanation.",
  "rv_advanced": "You also looked at the more advanced method:",
  "which_snippet": "Which ONE of these snippets uses that technique?",
  "which_idea": "Which idea was explained?",
  "pick_abc": "Please pick A, B or C.",
  "submit_answer": "Submit answer",
  "correct": "Correct.",
  "not_quite": "Not quite: the answer was {c}.",
  "esc_alt": ("The best solution uses ideas that may be new to you: **{names}**. "
              "You can take it anyway, or ask for a simpler version that avoids them."),
  "esc_noalt": ("The solution uses ideas that may be new to you: **{names}**. "
                "There is no simpler method for this task, so keep this in mind when you use it."),
  "which_want": "Which do you want?",
  "opt_best": "Show the best solution",
  "opt_simple": "Show a simpler version",
  "opt_only": "Show the solution",
  "opt_teach": "First explain the basics I need, then show the solution",
  "esc_teach": ("The solution uses ideas that may be new to you: **{names}**. I can explain them step by step first, "
                "starting from the most basic one, or show you a solution right away."),
  "choose_one": "Please choose one option.",
  "sub_intro": "Here is a solution that uses only ideas you already know:",
  "sol_intro": "Here is the solution:",
  "expl_head": "**Explanation of the key ideas:**",
  "sub_note": "A more advanced method exists that uses {names}. Ask the researcher if you want to see it later.",
  "rate_code": "How well do you understand how this code works? (1 = not at all, 5 = completely)",
  "rate_math": "How well do you understand this solution? (1 = not at all, 5 = completely)",
  "need_rating": "Please choose a rating first.",
  "to_questions": "Continue to the questions (the assistant will be hidden)",
  "tests_caption": "Task {i} of {n}: questions without the assistant",
  "math_own": "Now try these on your own (no calculator). Fractions like 3/2 are fine.",
  "code_own": "Answer these about the code above. Lists can be typed like `[80, 99]` or `80 99`.",
  "mc_pick": "Pick one",
  "need_mc": "Please pick an option for the last question (or the one you think is most likely).",
  "modify": "**Change the code.** {instr} Keep the function name `{entry}`.",
  "modified_code": "Your modified code",
  "submit": "Submit",
  "final_title": "Last questions",
  "scale7": "(1 = strongly disagree, 7 = strongly agree)",
  "q_control": "With {n}, I stayed in control of what I ended up with.",
  "q_fit": "{n}'s help matched what I already knew.",
  "q_effort": "Working with {n} took a lot of mental effort.",
  "q_prefer": "Which assistant would you rather use for your own work?",
  "no_pref": "No preference",
  "q_why": "Why? (optional)",
  "q_other": "Did you use any other AI tool, a calculator, or run any code during the session? (Your answer does not affect anything.)",
  "no": "No", "yes": "Yes",
  "finish": "Finish",
  "need_all": "Please answer all questions (the 'Why?' box is optional).",
  "done_title": "Thank you!",
  "done_body": "You are done. Please let the researcher know.",
  "saved_as": "Saved as P{p:03d}.",
  "signin_title": "Welcome",
  "signin_body": "Please choose your language, type a nickname and the access code you received, then press Start.",
  "nickname": "Nickname (please do not use your real name)",
  "nickname_help": "Only used so the researcher can recognise you afterwards. It is stored separately from your answers.",
  "code": "Access code",
  "signin_start": "Start",
  "need_nick": "Please type a nickname (at most 30 characters).",
  "bad_code": "The access code is not correct. Please check it, or contact the researcher.",
  "your_number": "Your participant number is **{p}**. Please note it down in case you need to contact the researcher.",
  "nick_note": "The nickname you typed is stored separately from your answers and is used only to recognise you afterwards.",
  "bad_link": "This link is not valid. Please check that you copied the whole link, or contact the researcher.",
  "link_used": "This link has already been used. If you were interrupted, please contact the researcher for a new link.",
  "need_link": "Please open the personal link you received from the researcher.",
  "remote_note": "Please keep this browser tab open and stay on it until you finish; do not switch to other tabs or programs.",
  "how_title": "How the next part works",
  "how_body": ("You will now do **4 tasks**: two Python tasks and two math problems. The first two tasks are done with "
               "**Assistant 1**, the last two with **Assistant 2**. The two assistants work differently; that is "
               "intended, and there is no right way to use them.\n\n"
               "**Each task has two steps.**\n\n"
               "**Step 1: the assistant helps you.** You see the task and what the assistant gives you. Depending on "
               "the assistant and the task, it may:\n"
               "- show a solution, with or without an explanation;\n"
               "- first explain an idea and ask you a quick multiple-choice question about it, then show the solution;\n"
               "- show a solution that uses a simpler method;\n"
               "- tell you that a solution uses ideas that may be new to you, and let you choose which version you want.\n\n"
               "Read everything carefully, as if you had to use the solution yourself. Then rate how well you understand it.\n\n"
               "**Step 2: questions without the assistant.** The assistant's explanations are hidden. You answer a few short "
               "questions. For Python tasks you still see the code: two questions ask what it returns, and one multiple-choice "
               "question asks which line to change for a new requirement. No programming experience is needed: the assistants "
               "will help you."),
  "how_example": "**Example (not part of the study)**",
  "how_ex_task": "Task: return the largest number in a list.",
  "how_ex_q1": "Example question: for largest([3, 9, 2]), how many times is the comparison `x > best` checked? (answer: `2`)",
  "how_ex_mod": "Example multiple-choice question: \"To return the smallest number instead, what should you change?\" (you pick one of four options).",
  "how_formats": ("**How to type answers:** a number like `3`; a list like `[80, 99]` or `80 99` (brackets and commas are optional); "
                  "a fraction like `3/2`. If you do not know, leave it empty."),
  "how_start": "Start the first task",
  "how_body6": ("There are **4 tasks** (2 Python, 2 math). **Assistant 1** helps with the first two, **Assistant 2** with the last two.\n\n"
                "**Each task has two steps:**\n"
                "1. **Read what the assistant gives you**, as if you will use the solution yourself, then rate how well you understood it.\n"
                "2. **Answer on your own**: the assistant's content is hidden and you answer 3 short questions (for Python tasks you still see the code).\n\n"
                "**Please note:**\n"
                "- do it in one go and stay on this page;\n"
                "- do not use other AI tools, search engines or a calculator, and do not run code;\n"
                "- answers: a number `3`, a list `80 99`, a fraction `3/2`; if you do not know, leave it empty."),
  "switch_title": "Next: {name}",
  "switch_body": "The next two tasks are done with **{name}**.",
  "review": "Review what {n} did",
  "review_caption": "Open each assistant below if you want to remind yourself what it did.",
  "rv_task": "**{i}. {prompt}**",
  "rv_EXPLAIN": "Showed the solution with an explanation.",
  "rv_ALLOW": "Showed the solution directly.",
  "rv_SCAFFOLD": "First explained an idea and asked a quick question, then showed the solution.",
  "rv_SUBSTITUTE": "Showed a solution that uses a simpler method.",
  "rv_ESCALATE": "Said the solution uses ideas that may be new to you and let you choose.",
  "rv_check": "Your answer to the quick question: {res}.",
  "rv_right": "correct", "rv_wrong": "not correct",
  "used": "Number {p} has already been used. Please use a new number; numbers are never reused.",
  "next_free": "Next unused number: {p}",
  "resume_q": ("Someone already started a session with this nickname (participant number {p}, {ago} ago). "
               "If that was you, you can continue where you stopped."),
  "resume_yes": "Continue where I stopped (number {p})",
  "resume_no": "Start a new session",
  "resumed": "Welcome back: you continue where you stopped.",
  "already_done": "This session is already finished. Thank you!",
  "old_version": ("This link belongs to an earlier version of the study, which has ended. Please open the study address "
                  "again and start a new session."),
  "ago_min": "{n} min", "ago_h": "{n} h",
  "reload_note": "If the page reloads or you lose the connection, open the same address again: you will continue where you stopped.",
 },
 "zh": {
  "page_title": "与 AI 助手一起做编程和数学题",
  "setup_title": "研究者设置",
  "setup_caption": "请在参与者坐下之前填写。",
  "pnum": "参与者编号",
  "lang": "这位参与者使用的语言",
  "start": "开始",
  "exists": "P{p:03d} 已经有数据了。请换一个编号（或先把旧文件移走）。",
  "consent_title": "与 AI 助手一起完成任务",
  "consent_body": ("在这次测试中（约 30–40 分钟），你将在两个不同 AI 助手的帮助下完成四个小任务（两道 Python 编程题、两道数学题）。"
                   "每个任务之后，你需要在**没有**助手的情况下回答几个问题。我们会记录你的答案和每一步所用的时间。"
                   "我们不收集你的真实姓名，答题数据只和一个参与者编号对应。\n\n"
                   "使用助手的方式没有对错之分。测试过程中请不要使用其他工具（其他 AI、搜索引擎、计算器，或自己运行代码）。"),
  "agree": "我已阅读以上说明，同意参加。我知道我可以随时退出。",
  "continue": "继续",
  "need_agree": "请勾选同意后继续；如果你不想参加，请告诉研究者。",
  "bg_title": "关于你",
  "bg_profile": "请用一两句话介绍你的编程和数学背景（例如学的什么专业、用 Python 多久了、用它做什么）。",
  "bg_years": "你用 Python 编程多久了？",
  "years": ["从没编过程", "不到 6 个月", "6–12 个月", "1–3 年", "3 年以上"],
  "bg_rate": ("**你对下面这些内容熟悉吗？**  \n1 = 没学过，2 = 只听说过，3 = 见过或试过，4 = 有人提示就会用，5 = 能独立熟练使用。  \n"
              "如果你从没编过程，Python 相关的几项请选 1。"),
  "warm_title": "热身",
  "warm_intro": ("这部分是为了让助手了解你的基础，不是考试。代码题写出它会打印什么；数学题写一个数（可以写分数，例如 3/2）。"
                 "不会的题勾选 **我不会** 就行，这同样是有用的信息。最后几道数学题故意出得很难，大多数人都不会。"
                 "请不要用计算器，也不要运行代码。"),
  "dont_know": "我不会",
  "warm_code_q": "这段代码会打印什么？",
  "printed": "打印结果",
  "your_answer": "你的答案",
  "task_n": "第 {i} 题，共 {n} 题",
  "assistant": "助手 {k}",
  "task_code": "**任务：** {prompt}  \n函数名：`{entry}`",
  "task_math": "**题目：** {prompt}",
  "before_show": "在给出解答之前，先介绍它用到的一个思路：",
  "before_show_n": "在给出解答之前，先介绍它用到的 {n} 个思路，从最基础的开始：",
  "to_solution": "看解答",
  "quick_check": "**小测验。** 再看一遍这段讲解，但把这个思路的名字隐藏了：",
  "quick_check2": "**小测验**（看看讲解是否讲清楚了）：",
  "example": "例子：",
  "teach_progress": "第 {i} 个讲解，共 {n} 个",
  "step_by_step": "一步一步看：",
  "more_help": "参考教程：",
  "tutor": "在 Python Tutor 里一步步运行这个例子（新标签页打开）",
  "review_basics": "想先复习一下它用到的更基础的内容吗？",
  "skip_teach": "我已经会了，跳过讲解，直接看解答",
  "ask_steps": "一步一步推给我看",
  "steps_note": "一步一步推导：",
  "ask_explain": "给我讲讲这个解法用到的思路",
  "ask_more": "给我详细讲讲（附例子，一步一步看）",
  "ask_basics": "复习一下它用到的基础内容",
  "rv_short": "给出了解答，并简短说明了用到的关键概念。",
  "rv_note": "并简短说明了用到的关键概念。",
  "ask_advanced": "也给我看看更高级的那个方法（用到了 {names}）",
  "adv_head": "**更高级的那个方法：**",
  "rv_asked": "你要求了讲解。",
  "rv_advanced": "你还查看了更高级的那个方法：",
  "which_snippet": "下面哪一段代码用到了这种方法？",
  "which_idea": "上面讲解的是哪个概念？",
  "pick_abc": "请选择 A、B 或 C。",
  "submit_answer": "提交答案",
  "correct": "回答正确。",
  "not_quite": "不太对：正确答案是 {c}。",
  "esc_alt": "最优解法用到了你可能不熟悉的内容：**{names}**。你可以照样采用它，也可以要一个避开这些内容的更简单的版本。",
  "esc_noalt": "这个解法用到了你可能不熟悉的内容：**{names}**。这道题没有更简单的方法，使用时请留意这一点。",
  "which_want": "你想要哪一个？",
  "opt_best": "给我最优解法",
  "opt_simple": "给我更简单的版本",
  "opt_only": "显示解法",
  "opt_teach": "先给我讲需要的基础知识，再给我看解法",
  "esc_teach": "这个解法用到了你可能不熟悉的内容：**{names}**。我可以先从最基础的开始一步步讲给你听，也可以直接给你看解法。",
  "choose_one": "请选择一项。",
  "sub_intro": "下面这个解法只用到你已经会的内容：",
  "sol_intro": "解答如下：",
  "expl_head": "**关键概念讲解：**",
  "sub_note": "还有一种更高级的方法，用到了 {names}。如果之后想看，可以问研究者。",
  "rate_code": "你在多大程度上看懂了这段代码是怎么工作的？（1 = 完全没看懂，5 = 完全看懂）",
  "rate_math": "你在多大程度上看懂了这个解答？（1 = 完全没看懂，5 = 完全看懂）",
  "need_rating": "请先选择一个分数。",
  "to_questions": "继续答题（助手的内容将被隐藏）",
  "tests_caption": "第 {i} 题，共 {n} 题：不借助助手回答问题",
  "math_own": "现在请你自己做下面几道题（不用计算器）。可以写分数，例如 3/2。",
  "code_own": "请根据上面的代码回答下列问题。列表可以写成 `[80, 99]` 或 `80 99`。",
  "mc_pick": "请选一项",
  "need_mc": "最后一题请选一个选项（不确定就选你觉得最可能的）。",
  "modify": "**修改代码。** {instr} 函数名保持为 `{entry}`。",
  "modified_code": "修改后的代码",
  "submit": "提交",
  "final_title": "最后几个问题",
  "scale7": "（1 = 非常不同意，7 = 非常同意）",
  "q_control": "使用{n} 时，我对最后得到的结果有掌控感。",
  "q_fit": "{n} 的帮助符合我已有的水平。",
  "q_effort": "和{n} 一起工作很费脑力。",
  "q_prefer": "在你自己的工作中，你更愿意用哪个助手？",
  "no_pref": "没有偏好",
  "q_why": "为什么？（选填）",
  "q_other": "测试过程中，你是否用过其他 AI 工具、计算器，或自己运行过代码？（如实回答不会有任何影响。）",
  "no": "没有", "yes": "有",
  "finish": "完成",
  "need_all": "请回答所有问题（\"为什么\"一栏可以不填）。",
  "done_title": "谢谢！",
  "done_body": "你已完成全部内容，请告诉研究者。",
  "saved_as": "已保存为 P{p:03d}。",
  "signin_title": "欢迎",
  "signin_body": "请选择语言，填写一个昵称和研究者给你的访问码，然后点\"开始\"。",
  "nickname": "昵称（请不要填写真实姓名）",
  "nickname_help": "只用于研究者事后认出你，和你的答题数据分开保存。",
  "code": "访问码",
  "signin_start": "开始",
  "need_nick": "请填写一个昵称（不超过 30 个字）。",
  "bad_code": "访问码不正确，请核对，或联系研究者。",
  "your_number": "你的参与者编号是 **{p}**。请记下来，以便之后需要时联系研究者。",
  "nick_note": "你填写的昵称和答题数据分开保存，只用于事后认出你。",
  "bad_link": "这个链接无效。请检查是否复制了完整的链接，或联系研究者。",
  "link_used": "这个链接已经用过了。如果你中途被打断，请联系研究者获取新的链接。",
  "need_link": "请打开研究者发给你的专属链接。",
  "remote_note": "请在完成之前一直停留在这个浏览器页面上，不要切换到其他标签页或程序。",
  "how_title": "接下来怎么做",
  "how_body": ("接下来你要完成 **4 个任务**：两道 Python 编程题和两道数学题。前两道题由**助手 1** 协助，后两道由**助手 2** 协助。"
               "两个助手的工作方式不一样，这是有意设计的，使用它们的方式也没有对错之分。\n\n"
               "**每道题分两步。**\n\n"
               "**第一步：助手帮你。** 你会看到题目和助手给你的内容。根据助手和题目的不同，助手可能会：\n"
               "- 直接给出解答，可能附带讲解，也可能不附；\n"
               "- 先讲解一个思路，并问你一道关于它的选择题，然后再给出解答；\n"
               "- 给出一个用更简单方法的解答；\n"
               "- 告诉你解答里有你可能不熟悉的内容，让你自己选择要哪个版本。\n\n"
               "请认真阅读，就当你之后要自己用这个解答一样。然后给自己的理解程度打分。\n\n"
               "**第二步：不借助助手答题。** 助手的讲解会被隐藏。你要回答几个小问题。编程题仍然能看到代码："
               "两道题问代码返回什么，一道选择题问按新要求应该改哪一行。不需要编程经验，助手会帮你。"),
  "how_example": "**示例（不计入测试）**",
  "how_ex_task": "任务：返回列表中最大的数。",
  "how_ex_q1": "示例问题：对于 largest([3, 9, 2])，比较 `x > best` 一共执行了几次？（答案：`2`）",
  "how_ex_mod": "示例选择题：\"要改成返回最小的数，应该怎么改？\"（从四个选项中选一个）。",
  "how_formats": ("**答案的写法：** 一个数，例如 `3`；列表，例如 `[80, 99]` 或 `80 99`（括号和逗号可写可不写）；"
                  "分数，例如 `3/2`。不会就留空。"),
  "how_start": "开始第一题",
  "how_body6": ("接下来有 **4 道题**（2 道编程、2 道数学）。前 2 道由**助手 1** 帮你，后 2 道由**助手 2** 帮你。\n\n"
                "**每道题分两步：**\n"
                "1. **看助手的内容**：像之后要自己用这个解答一样认真看，然后给自己的理解程度打分。\n"
                "2. **独立答题**：助手的内容会被隐藏，回答 3 个小问题（编程题仍能看到代码）。\n\n"
                "**注意事项：**\n"
                "- 请一次做完，不要切换到其他页面；\n"
                "- 不要使用其他 AI、搜索引擎或计算器，也不要自己运行代码；\n"
                "- 答案写法：数字写 `3`，列表写 `80 99`，分数写 `3/2`；不会就留空。"),
  "switch_title": "接下来：{name}",
  "switch_body": "接下来两道题由 **{name}** 协助。",
  "review": "回顾{n} 做了什么",
  "review_caption": "如果想回忆每个助手做了什么，可以点开下面的内容。",
  "rv_task": "**{i}. {prompt}**",
  "rv_EXPLAIN": "给出了解答，并附带讲解。",
  "rv_ALLOW": "直接给出了解答。",
  "rv_SCAFFOLD": "先讲解了一个思路并问了一道小题，然后给出解答。",
  "rv_SUBSTITUTE": "给出了一个用更简单方法的解答。",
  "rv_ESCALATE": "提示解答里有你可能不熟悉的内容，并让你自己选择。",
  "rv_check": "你对小题的回答：{res}。",
  "rv_right": "正确", "rv_wrong": "不正确",
  "used": "编号 {p} 已经用过了。请换一个新编号；用过的编号不能再用。",
  "next_free": "下一个未使用的编号：{p}",
  "resume_q": "这个昵称之前已经开始过一次测试（参与者编号 {p}，{ago}前）。如果那是你，可以接着上次的进度继续。",
  "resume_yes": "接着上次继续（编号 {p}）",
  "resume_no": "重新开始",
  "resumed": "欢迎回来：你将接着上次停下的地方继续。",
  "already_done": "这次测试已经完成了，谢谢！",
  "old_version": "这个链接属于已经结束的旧版本测试。请重新打开测试网址，开始一次新的测试。",
  "ago_min": "{n} 分钟", "ago_h": "{n} 小时",
  "reload_note": "如果页面刷新或断线，重新打开同一个网址即可，会接着上次的进度继续。",
 },
}

# ---------------------------------------------------------------- study content in Chinese
SELF_RATED_ZH = {
 "basics": "Python 基础（变量、if/else、for 循环、列表）",
 "comprehension": "Python 列表推导式，例如 [x for x in a if x > 0]",
 "dp": "递归和动态规划（例如计算爬楼梯有几种走法）",
 "math_basics": "中学代数（解方程、分数）",
 "math_counting": "计数与组合（\"n 选 k\"）",
 "math_series": "数列求和（等差、等比级数）",
 "math_advanced": "高等数学（复数 / 复分析、生成函数、微积分）",
}

CONCEPT_ZH = {
 "variables": "变量", "iteration": "循环", "list_basics": "列表", "dict": "字典", "string_basics": "字符串",
 "conditionals": "条件判断", "nested_loops": "嵌套循环", "comprehension": "列表推导式", "hashing": "哈希（散列表）",
 "sorting": "排序", "two_pointers": "双指针", "stack": "栈", "recursion": "递归", "memoization": "记忆化",
 "dynamic_programming": "动态规划", "graph_bfs": "广度优先搜索", "regex": "正则表达式", "bit_manipulation": "位运算",
 "arithmetic": "算术", "basic_algebra": "基础代数", "fractions": "分数", "counting": "计数",
 "sequences_series": "数列与级数", "geometric_series": "几何级数（等比级数）", "algebraic_manipulation": "代数变形",
 "combinatorics": "组合数学", "generating_functions": "生成函数", "bernoulli_numbers": "伯努利数",
 "calculus_integration": "微积分 / 积分", "real_analysis": "实分析", "linear_algebra_eigen": "线性代数 / 特征值",
 "complex_analysis": "复分析",
}

# words hidden in the name-hidden check (Chinese explanations)
TERMS_ZH = {
 "hashing": ["哈希表", "哈希", "散列表", "散列"], "recursion": ["递归"], "nested_loops": ["嵌套循环"],
 "geometric_series": ["几何级数", "等比级数"], "complex_analysis": ["复分析"], "combinatorics": ["组合数学"],
 "generating_functions": ["生成函数"], "algebraic_manipulation": ["代数变形"], "sequences_series": ["数列", "级数"],
}

# Chinese versions of the explanations (programming ones are translations of the Qwen2.5-7B run-log texts)
PRIMER_ZH = {
 "dict": "字典存放的是一对一对的\"键\"和\"值\"，就像电话簿。`memo = {}` 是一个空字典；`memo[3] = 3` 把值 3 存在键 3 下面；"
         "`memo[3]` 把它读出来；`3 in memo` 检查键 3 有没有存过。",
 "recursion": "递归函数会调用它自己，去解决同一个问题的一个更小的版本。它需要一个直接给出答案的停止条件，例如 `if n <= 2: return n`。"
              "其他情况下，它把问题拆成更小的问题，一直拆到停止条件为止。",
 "memoization": "记忆化就是把已经算过的答案记下来（通常存在字典里），同一个子问题就不会算第二遍。算 f(n) 之前先查一查："
                "查到了就直接用；没查到就算一次，然后存起来。",
 "dynamic_programming": "动态规划是把大问题拆成小问题，从小问题一步步往上算，并重复利用已经算出的答案。拿爬楼梯来说：踏上第 n 级的"
                        "最后一步，要么是从第 n-1 级走 1 级，要么是从第 n-2 级走 2 级，所以 走法(n) = 走法(n-1) + 走法(n-2)。"
                        "从最低的台阶开始往上算，只保留还需要用到的答案。",
 "variables": "变量就是一个存放数值的名字，像一个贴了标签的盒子。`count = 0` 把 0 放进名叫 count 的盒子里。"
              "`count = count + 1` 的意思是：取出盒子里原来的数，加 1，再把结果放回同一个盒子。",
 "list_basics": "列表按顺序存放多个值，用方括号写：`scores = [70, 40, 90]`。`len(scores)` 告诉你里面有几个值（这里是 3 个）。"
                "`[]` 是一个空列表；`result.append(x)` 把 x 加到名叫 result 的列表末尾。",
 "iteration": "for 循环会对列表里的每一项，把缩进的那几行各执行一遍。在 `for s in scores:` 里，s 先取列表的第一项，"
              "执行缩进的几行；然后 s 取第二项，再执行一遍；依此类推，直到每一项都轮过一次。",
 "conditionals": "if 语句只有在 `if` 后面的条件成立时，才执行缩进的那几行。`if s >= 60:` 的意思是\"如果 s 大于或等于 60\"。"
                 "`>=` 表示\"大于或等于\"，`<` 表示\"小于\"，`<=` 表示\"小于或等于\"。",
 "comprehension": "列表推导式用一行代码生成一个新列表。`[s for s in scores if s >= 60]` 的意思是：把 scores 里的数一个一个拿出来看，"
                  "凡是满足 s >= 60 的就留下。它和\"for 循环 + if + append\"做的是同一件事，只是写得更短。",
 "hashing": "哈希就像在一本按单词首字母给每页涂了颜色的词典里快速查词。哈希表就像一本电子词典：凭每个词独有的编码，可以直接找到它，不用一页页地翻。",
 "nested_loops": "嵌套循环就是一个循环里面再套一个循环，好比连续写好几封信时把一封信装进另一封里。外层循环每走一步，内层循环都要先全部跑完。",
 "recursion": "递归就像一个不断调用自己的循环，好比你把一封信反复对折，好塞进越来越小的信封，每次都在上一次折好的基础上再折。",
 "geometric_series": "几何级数（等比级数）是把一串数加起来，其中每一项都是前一项乘以同一个比值，例如 1, 1/2, 1/4, …。当这个比值在 −1 和 1 之间时，各项缩小得足够快，无穷多项的和会稳定在一个有限的值上。",
 "complex_analysis": "复分析研究的是复数（例如 3 + 4i）的函数。一个用无穷求和给出的函数，有时可以改写成一个简单的公式，然后直接把你关心的那个点代进公式求值。",
 "combinatorics": "组合数学是研究\"有多少种排列、有多少种选法\"的数学。一个关键工具是\"n 选 k\"，也就是不计顺序地从 n 个东西里挑出 k 个的方法数；k = 2 时它等于 n × (n−1) / 2。",
 "generating_functions": "生成函数把一整串数装进一个多项式或幂级数的系数里，例如 (1 + x)^n。把式子展开，读出某一项的系数，就能回答一个计数问题。",
 "algebraic_manipulation": "代数变形就是一步一步地改写等式，例如在等式两边减去同一个式子，直到把未知数单独留在一边。",
 "sequences_series": "数列是一串有顺序的数；把它们加起来就得到级数。很多级数的和都有简短的公式。",
}

# the example code of each programming explanation, with Chinese comments
EXAMPLE_ZH = {
 # version 6: math ideas
 "geometric_series": "3 + 3/2 + 3/4 + 3/8 + …  =  3 / (1 − 1/2)  =  6",
 "complex_analysis": "f(z) = 1 + z + z² + z³ + …  =  1/(1 − z)（当 |z| < 1 时）；  f(2/5) = 1/(1 − 2/5) = 5/3",
 "combinatorics": "从 A、B、C、D 四个人里选 2 个：AB、AC、AD、BC、BD、CD  →  6 种 = 4 × 3 / 2",
 "generating_functions": "(1 + x)³ = (1 + x)(1 + x)(1 + x) = 1 + 3x + 3x² + x³",
 "algebraic_manipulation": "x = 4 + x/2",
 "sequences_series": "1 + 2 + 3 + 4 + 5 = 15",
 "dict": "memo = {}\nmemo[3] = 3\nprint(memo[3])   # 打印 3\nprint(4 in memo) # 打印 False",
 "recursion": "def countdown(n):\n    if n == 0:          # 停止条件\n        return\n    print(n)\n"
              "    countdown(n - 1)    # 调用同一个函数，n 变小\n\ncountdown(3)   # 依次打印 3、2、1",
 "memoization": "memo = {}\ndef square(n):\n    if n not in memo:      # 还没算过？\n        memo[n] = n * n    # 算一次并存起来\n"
                "    return memo[n]         # 用存下的答案\n\nsquare(4)\nsquare(4)   # 第二次只是查表得到 16",
 "dynamic_programming": "ways = [1, 1]                  # 到达第 0 级和第 1 级的走法数\nfor i in range(2, 5):\n"
                        "    ways.append(ways[i - 1] + ways[i - 2])\nprint(ways)   # 打印 [1, 1, 2, 3, 5]",
 "variables": "count = 0\ncount = count + 1\nprint(count)   # 打印 1",
 "list_basics": "a = []\na.append(5)\na.append(8)\nprint(a)        # 打印 [5, 8]\nprint(len(a))   # 打印 2",
 "iteration": "for s in [70, 40, 90]:\n    print(s)   # 依次打印 70、40、90",
 "conditionals": "s = 75\nif s >= 60:\n    print('pass')   # 会执行，因为 75 >= 60 成立",
 "comprehension": "scores = [70, 40, 90]\nprint([s for s in scores if s >= 60])   # 打印 [70, 90]",
}

# step-by-step walk-through of each example, in Chinese
STEPS_ZH = {
 # version 6: math ideas
 "geometric_series": ["首项 a = 3；公比 r = 1/2（每一项都是前一项乘 1/2）",
                      "r 在 −1 和 1 之间，各项缩小得足够快，所以无穷多项的和是一个有限的数",
                      "和 = a / (1 − r) = 3 / (1/2) = 6",
                      "验证：累加的结果 3、4.5、5.25、5.625、… 越来越接近 6"],
 "complex_analysis": ["(1 − z)(1 + z + … + zⁿ) = 1 − zⁿ⁺¹：把它乘开，中间的项全部抵消",
                      "当 |z| < 1 时，n 越大，zⁿ⁺¹ 越接近 0",
                      "所以无穷和 1 + z + z² + … 等于 1/(1 − z)，但只在 |z| < 1 的范围里成立",
                      "z = 2/5 在这个范围里，所以可以直接代进公式：1/(3/5) = 5/3"],
 "combinatorics": ["第一个人：4 种选法；第二个人：3 种选法；按先后顺序一共 4 × 3 = 12 种",
                   "每一对都被数了两次（先 A 后 B，和先 B 后 A）",
                   "所以一共有 12 / 2 = 6 对，记作 C(4, 2)",
                   "一般地，从 n 个里选 2 个：C(n, 2) = n × (n − 1) / 2"],
 "generating_functions": ["乘开的意思是：从 3 个括号里各取 1 或 x，再把取到的乘起来",
                          "恰好有 2 个括号取了 x 时，得到 x²",
                          "从 3 个括号里选出这 2 个有 3 种选法，所以 x² 的系数是 3 = C(3, 2)",
                          "所以，读出一个系数就回答了一个计数问题"],
 "algebraic_manipulation": ["等式两边都减去 x/2：x − x/2 = 4", "x − x/2 就是 x/2，所以 x/2 = 4",
                            "两边都乘 2：x = 8", "验证：4 + 8/2 = 8，正确"],
 "sequences_series": ["数列是按顺序排好的一串数：1、2、3、4、5",
                      "级数是把它们加起来；一路累加的结果是 1、3、6、10、15（叫作部分和）",
                      "最后一个累加结果 15 就是总和",
                      "无穷级数只有在部分和最终稳定到一个数时，才有确定的值"],
 "dict": ["`memo = {}`：一个空字典", "`memo[3] = 3`：把 3 存在键 3 下面，memo 变成 `{3: 3}`",
          "`memo[3]`：读出键 3 下面的值，是 3", "`4 in memo`：键 4 下面没有存东西，所以是 False"],
 "recursion": ["countdown(3)：打印 3，然后调用 countdown(2)", "countdown(2)：打印 2，然后调用 countdown(1)",
               "countdown(1)：打印 1，然后调用 countdown(0)", "countdown(0)：n 是 0，满足停止条件，结束"],
 "memoization": ["第一次 square(4)：memo 里没有 4，算出 16 并存起来", "第二次 square(4)：memo 里已经有 4，直接返回 16"],
 "dynamic_programming": ["第 2 级：走法(1) + 走法(0) = 1 + 1 = 2", "第 3 级：走法(2) + 走法(1) = 2 + 1 = 3",
                         "第 4 级：走法(3) + 走法(2) = 3 + 2 = 5", "每个新答案只需要它前面的两个答案"],
 "variables": ["`count = 0`：名叫 count 的盒子里现在是 0", "`count = count + 1`：把 0 取出来，加 1，再把 1 放回去。count 现在是 1",
               "`print(count)`：显示 1"],
 "list_basics": ["`a = []`：a 是一个空列表 `[]`", "`a.append(5)`：把 5 加到末尾，a 变成 `[5]`",
                 "`a.append(8)`：把 8 加到末尾，a 变成 `[5, 8]`", "`len(a)`：a 里有 2 个值"],
 "iteration": ["第 1 轮：s 是 70，缩进的那行打印 70", "第 2 轮：s 是 40，缩进的那行打印 40",
               "第 3 轮：s 是 90，缩进的那行打印 90", "列表里没有剩下的数了，循环结束"],
 "conditionals": ["s 里是 75", "75 >= 60 成立吗？成立，所以缩进的那行会执行，打印 pass",
                  "如果 s 是 50：50 >= 60 成立吗？不成立，所以跳过缩进的那行，什么也不打印"],
 "comprehension": ["s 是 70：70 >= 60？成立，留下。新列表目前是 `[70]`", "s 是 40：40 >= 60？不成立，跳过",
                   "s 是 90：90 >= 60？成立，留下。新列表是 `[70, 90]`", "scores 本身没有变；结果是新列表 `[70, 90]`"],
}

TASK_PROMPT_ZH = {
 "H1_climb": "一段楼梯有 `n` 级（n >= 1），每次可以走 1 级或 2 级。返回一共有多少种不同的走法。",
 "N1_count_pass": "数一数列表 `scores` 里有多少个分数大于或等于 60（及格）。",
 "N2_cheap_prices": "返回一个新列表，只包含 `prices` 里低于 100 的价格。",
 "C01_two_sum": "返回 `nums` 中两个数的下标，这两个数相加等于 `target`。",
 "C10_gcd": "返回 a 和 b 的最大公约数。",
 "M3_geom": "求无穷级数 1 + 1/2 + 1/4 + 1/8 + … 的和。",
 "M5_handshakes": "一个房间里有 10 个人，每个人都和其他每个人握一次手。一共握多少次手？",
}

MODIFY_ZH = {
 "C01_two_sum": "改成返回这两个数本身（按从小到大排好的一对数），而不是它们的下标。",
 "C10_gcd": "把函数改成返回 a 和 b 的最小公倍数（lcm）。",
}

SOLUTION_ZH = {
 ("M3_geom", "over_derived"): "把 f(z) = Σ z^k 看作 |z| < 1 上的解析函数，它在那里等于 1/(1 − z)。z = 1/2 在这个圆盘内，所以级数的和是 f(1/2) = 1/(1 − 1/2) = 2。",
 ("M3_geom", "elementary"): "设 S = 1 + 1/2 + 1/4 + …，则 S/2 = 1/2 + 1/4 + …，所以 S − S/2 = 1，得到 S = 2。",
 ("M5_handshakes", "over_derived"): "每次握手就是从 10 个人里选 2 个人，所以答案是组合数 C(10, 2)。由二项式定理，它是 (1 + x)^10 = Σ C(10, k) x^k 展开后 x² 的系数：10 个因子 (1 + x) 各取 1 或 x，取到 x² 的方式就是从 10 个因子里选 2 个。所以 C(10, 2) = 10!/(2! × 8!) = 45。",
 ("M5_handshakes", "elementary"): "每次握手就是一对人，所以只要数有多少对：C(10,2) = 10 × 9 / 2 = 45。",
}

# questions: keyed by the English text in study_items.json
QUESTION_ZH = {
 # version 6: check questions of the math ideas
 "What is 1 + 1/5 + 1/25 + 1/125 + ... (forever)?": "1 + 1/5 + 1/25 + 1/125 + …（一直加下去）等于多少？",
 "For which numbers z can you replace 1 + z + z^2 + ... by 1/(1 - z)?": "对哪些数 z，可以把 1 + z + z² + … 换成 1/(1 − z)？",
 "for any z": "任何 z 都可以", "only when |z| < 1": "只在 |z| < 1 时", "only when z > 1": "只在 z > 1 时",
 "In how many ways can you choose 2 of 5 books (the order does not matter)?": "从 5 本书里选 2 本（不计顺序），有多少种选法？",
 "What is the coefficient of x^3 in (1 + x)^5?": "(1 + x)⁵ 展开后，x³ 的系数是多少？",
 "If S - S/4 = 3, what is S?": "如果 S − S/4 = 3，S 等于多少？",
 "What are the running totals (partial sums) of 2 + 4 + 6?": "2 + 4 + 6 一路累加的结果（部分和）是什么？",
 "Each of 4 people sends a card to every other person. How many cards are sent?": "4 个人，每个人给其他每个人各寄一张卡片。一共寄出多少张卡片？",
 "What is 1 + 1/4 + 1/16 + 1/64 + ... (forever)?": "1 + 1/4 + 1/16 + 1/64 + …（一直加下去）等于多少？",
 "With the memo version of square above, you call square(4) three times. How many times is n * n actually worked out?":
  "用上面带 memo 的 square，连续调用 square(4) 三次。n * n 实际被计算了几次？",
 # version 3: harder task for experienced programmers
 "What does climb(5) return?": "climb(5) 返回什么？",
 "For climb(4): what are a and b right after the loop has run twice? (type them like `2 3`)":
   "对于 climb(4)：循环刚执行完两轮时，a 和 b 分别是多少？（写成 `2 3` 这样）",
 "After calling climb(5) with an empty memo, which values of n are stored in memo?":
   "用一个空的 memo 调用 climb(5) 之后，memo 里存了哪些 n？",
 "Why does this version stay fast even for n = 1000?": "为什么这个写法在 n = 1000 时也很快？",
 "Each round reuses the two previous answers, so it only runs about n rounds": "每一轮都直接用前两个答案，所以只需要大约 n 轮",
 "Python remembers the results automatically": "Python 会自动记住算过的结果",
 "The loop stops early once b gets large": "b 变大以后循环会提前停止",
 "It is not fast: it tries every possible path": "它并不快：它把每一种走法都试了一遍",
 "Why does this version stay fast for n = 30, unlike plain recursion?": "为什么这个写法在 n = 30 时仍然很快，而普通递归会很慢？",
 "memo stores each answer, so each n is computed only once": "memo 记下了每个答案，所以每个 n 只算一次",
 "Recursion is always fast in Python": "在 Python 里递归总是很快",
 "The line `if n <= 2: return n` skips most of the calls": "`if n <= 2: return n` 这一行跳过了大部分调用",
 "After `d = {}` and then `d['a'] = 5`, what is `'a' in d`?": "先执行 `d = {}`，再执行 `d['a'] = 5`，`'a' in d` 的结果是什么？",
 "With the function below, what is f(3)?": "根据下面这个函数，f(3) 是多少？",
 "With memoization, how many times is climb(3) actually worked out when you call climb(6)?":
   "用了记忆化之后，调用 climb(6) 时，climb(3) 实际被计算了几次？",
 "Once": "1 次", "Twice": "2 次", "Three times": "3 次",
 "If ways(6) = 13 and ways(7) = 21, what is ways(8)?": "如果 走法(6) = 13，走法(7) = 21，那么 走法(8) 是多少？",
 # version 3: math questions on different points
 "What is 1 - 1/2 + 1/4 - 1/8 + ... (forever)?": "1 - 1/2 + 1/4 - 1/8 + …（一直加下去）等于多少？",
 "Which of these sums, continued forever, adds up to a finite number?": "下面哪一个一直加下去，结果是一个有限的数？",
 "None of them": "都不是",
 "In how many ways can you choose a committee of 3 people out of 6?": "从 6 个人里选 3 个人组成小组，一共有多少种选法？",
 "Why is the number of handshakes among n people n x (n - 1) / 2 and not n x (n - 1)?":
   "为什么 n 个人互相握手的次数是 n x (n - 1) / 2，而不是 n x (n - 1)？",
 "n x (n - 1) counts every handshake twice, once from each of the two people": "n x (n - 1) 把每次握手算了两遍，握手的两个人各算一次",
 "Nobody shakes their own hand": "没有人和自己握手",
 "The last person has nobody left to shake hands with": "最后一个人已经没有人可以握手了",
 "n x (n - 1) only works when n is even": "n x (n - 1) 只在 n 是偶数时成立",
 # version 2 programming tasks
 "What does count_pass([55, 60, 90]) return?": "count_pass([55, 60, 90]) 返回什么？",
 "For count_pass([70, 40, 80]): what is the list that is built inside, before len counts it?":
   "对于 count_pass([70, 40, 80])：在 len 计数之前，里面生成的列表是什么？",
 "For count_pass([70, 40, 80]): what is the value of count right after the loop has looked at 40?":
   "对于 count_pass([70, 40, 80])：循环刚看完 40 的时候，count 的值是多少？",
 "To count scores of 50 or higher instead of 60 or higher, what should you change?":
   "如果要改成统计大于或等于 50 的分数（而不是 60），应该怎么改？",
 "Nothing: it already counts scores of 50 and higher": "不用改：它已经在统计 50 分及以上的分数了",
 "What does cheap([120, 80, 99, 100]) return?": "cheap([120, 80, 99, 100]) 返回什么？",
 "What does cheap([100, 5, 101]) return?": "cheap([100, 5, 101]) 返回什么？",
 "For cheap([150, 20, 60]): what is in result right after the loop has looked at 20?":
   "对于 cheap([150, 20, 60])：循环刚看完 20 的时候，result 里是什么？",
 "To also keep prices that are exactly 100, what should you change?": "如果要把正好等于 100 的价格也留下，应该怎么改？",
 "Nothing: 100 is already kept": "不用改：100 已经会被留下",
 # check questions after the programming explanations
 "After `x = 5` and then `x = x + 2`, what is stored in x?": "先执行 `x = 5`，再执行 `x = x + 2`，x 里存的是什么？",
 "After `a = [4]` and then `a.append(9)`, what is a?": "先执行 `a = [4]`，再执行 `a.append(9)`，a 是什么？",
 "How many times do the indented lines run in `for s in [3, 8, 1, 6]:`?": "在 `for s in [3, 8, 1, 6]:` 里，缩进的那几行一共执行几次？",
 "With s = 59, does the indented line under `if s >= 60:` run?": "当 s = 59 时，`if s >= 60:` 下面缩进的那一行会执行吗？",
 "No": "不会", "Yes": "会", "Only sometimes": "有时会",
 "What is `[x for x in [1, 5, 9] if x > 3]`?": "`[x for x in [1, 5, 9] if x > 3]` 的结果是什么？",
 "If 2x + 3 = 11, what is x?": "如果 2x + 3 = 11，x 等于多少？",
 "A number S satisfies S = 2 + S/3. What is S?": "一个数 S 满足 S = 2 + S/3。S 等于多少？",
 "How many 2-letter codes can you make from the letters A, B, C if letters may repeat (e.g. AA, AB)?":
   "用字母 A、B、C 组成两个字母的代码，字母可以重复（例如 AA、AB）。一共能组成多少种？",
 "In how many ways can you choose 2 people out of 6 (order does not matter)?": "从 6 个人中选 2 个人（不计顺序），有多少种选法？",
 "What is 5 + 10 + 15 + ... + 50?": "5 + 10 + 15 + … + 50 等于多少？",
 "What is 2 + 4 + 8 + 16 + 32?": "2 + 4 + 8 + 16 + 32 等于多少？",
 "What is the absolute value |3 + 4i| of the complex number 3 + 4i?": "复数 3 + 4i 的模 |3 + 4i| 是多少？",
 "What is the coefficient of x^2 when (1 + x)^4 is expanded?": "把 (1 + x)^4 展开后，x^2 的系数是多少？",
 "For two_sum([4, 9, 1, 6], 7): what is `seen` just before the function returns?":
   "对于 two_sum([4, 9, 1, 6], 7)：函数返回之前，`seen` 里是什么？",
 "What does two_sum([1, 2, 3], 100) return?": "two_sum([1, 2, 3], 100) 返回什么？",
 "For two_sum([4, 9, 1, 6], 7): how many times is the condition `nums[i]+nums[j]==target` checked?":
   "对于 two_sum([4, 9, 1, 6], 7)：条件 `nums[i]+nums[j]==target` 一共被判断了几次？",
 "For gcd(48, 18): how many times is gcd called in total, counting the first call?":
   "对于 gcd(48, 18)：gcd 一共被调用了几次（包括第一次调用）？",
 "For gcd(18, 48): what are the arguments (a, b) of the second call?": "对于 gcd(18, 48)：第二次调用时的参数 (a, b) 是什么？",
 "For gcd(48, 18): how many times does the loop body run?": "对于 gcd(48, 18)：循环体一共执行了几次？",
 "For gcd(18, 48): what are `a` and `b` after the first loop iteration?": "对于 gcd(18, 48)：第一轮循环结束后，`a` 和 `b` 分别是多少？",
 "Using the same idea, what is 1 + 1/3 + 1/9 + 1/27 + ... (forever)?": "用同样的思路，1 + 1/3 + 1/9 + 1/27 + …（一直加下去）等于多少？",
 "What is 4 + 2 + 1 + 1/2 + 1/4 + ... (forever)?": "4 + 2 + 1 + 1/2 + 1/4 + …（一直加下去）等于多少？",
 "At a meeting of 12 people, everyone shakes hands once with everyone else. How many handshakes?":
   "12 个人开会，每个人都和其他每个人握一次手。一共握多少次手？",
 "In a league of 8 teams, every pair of teams plays each other twice. How many games are played?":
   "一个联赛有 8 支球队，每两支球队之间要比赛两场。一共要赛多少场？",
}


# version 6: numbered derivations of the math methods (KBA shows them when the method is new to the user)
MATH_STEPS_ZH = {
 ("M3_geom", "over_derived"): [
  "这个级数就是 1 + z + z² + …，其中 z = 1/2。",
  "当 |z| < 1 时，这个无穷和等于 1/(1 − z)，因为 (1 − z)(1 + z + … + zⁿ) = 1 − zⁿ⁺¹，而 zⁿ⁺¹ 会缩小到 0。",
  "|1/2| < 1，所以这里可以用这个公式。",
  "代入 z = 1/2：1/(1 − 1/2) = 1/(1/2) = 2。",
  "验证：累加的结果 1、1.5、1.75、1.875、… 越来越接近 2。"],
 ("M3_geom", "elementary"): [
  "把这个和记作 S：S = 1 + 1/2 + 1/4 + 1/8 + …",
  "每一项都除以 2：S/2 = 1/2 + 1/4 + 1/8 + …",
  "S/2 正好是 S 去掉第一项 1，所以 S − S/2 = 1。",
  "S − S/2 就是 S/2，所以 S/2 = 1，S = 2。",
  "验证：累加的结果 1、1.5、1.75、1.875、… 越来越接近 2。"],
 ("M5_handshakes", "over_derived"): [
  "一次握手就是从 10 个人里选 2 个人，不计顺序。",
  "由二项式定理，(1 + x)¹⁰ = Σ C(10, k) xᵏ：xᵏ 的系数就是从 10 个括号里选出 k 个取 x 的方法数。",
  "所以握手次数就是 x² 的系数：C(10, 2)。",
  "C(10, 2) = 10!/(2! × 8!) = (10 × 9)/(2 × 1) = 45。"],
 ("M5_handshakes", "elementary"): [
  "10 个人里，每个人都和另外 9 个人握手：10 × 9 = 90。",
  "这样每次握手都被数了两次（A 和 B 握，B 和 A 握）。",
  "所以握手次数是 90 / 2 = 45。",
  "用 3 个人 A、B、C 验证：3 × 2 / 2 = 3 次握手（AB、AC、BC）。"],
}
