"""Built-in career data and offline logic. Used when Gemini is unavailable,
and as the reference list for the Career Path Explorer."""

CAREERS = [
    {"title": "Full-Stack Web Developer", "areas": ["Web & Apps", "Cloud & DevOps"],
     "description": "Builds websites and web apps from the screens people use to the servers and databases behind them.",
     "simple": "You build the things people click on, and the logic that makes them work.",
     "technical_skills": ["HTML/CSS", "JavaScript", "Git", "SQL", "React", "Python"],
     "soft_skills": ["Problem Solving", "Teamwork", "Communication", "Time Management"],
     "beginner_projects": ["Personal portfolio website", "To-do app with a database", "Blog with user login"],
     "difficulty": "Intermediate", "learning": "Steady practice with several tools; lots of small projects.",
     "future_opportunities": ["Frontend or backend specialist", "Mobile and web app developer", "Startup product engineer"]},
    {"title": "Data Analyst", "areas": ["Data & Analytics", "Business & Marketing"],
     "description": "Turns raw data into charts and insights that help teams make decisions.",
     "simple": "You answer questions with numbers and explain the answer clearly.",
     "technical_skills": ["SQL", "Excel", "Data Visualization", "Python", "Statistics", "Git"],
     "soft_skills": ["Critical Thinking", "Communication", "Problem Solving", "Writing"],
     "beginner_projects": ["Dashboard of a public dataset", "Sales analysis in Excel", "SQL queries on a sample database"],
     "difficulty": "Beginner", "learning": "Gentle start with Excel and SQL; statistics grows with practice.",
     "future_opportunities": ["Business or product analyst", "Data engineer (with more coding)", "Data scientist (with more maths)"]},
    {"title": "Machine Learning Engineer", "areas": ["Artificial Intelligence", "Data & Analytics", "Research"],
     "description": "Builds and tests models that learn from data, such as recommendation, vision or language features.",
     "simple": "You teach computers to find patterns, then put that into real products.",
     "technical_skills": ["Python", "Machine Learning", "Statistics", "SQL", "Git", "Data Visualization"],
     "soft_skills": ["Critical Thinking", "Problem Solving", "Writing", "Teamwork"],
     "beginner_projects": ["House price predictor", "Spam message classifier", "Image classifier with a pretrained model"],
     "difficulty": "Advanced", "learning": "Needs maths, programming and patience; expect a longer learning curve.",
     "future_opportunities": ["Applied AI engineer", "Research assistant or researcher", "MLOps engineer"]},
    {"title": "UI/UX Designer", "areas": ["Design & Creativity", "Web & Apps"],
     "description": "Designs how apps and websites look and feel so they are easy and pleasant to use.",
     "simple": "You make digital products simple for real people to use.",
     "technical_skills": ["Figma", "HTML/CSS", "Data Visualization", "JavaScript"],
     "soft_skills": ["Creativity", "Communication", "Critical Thinking", "Teamwork"],
     "beginner_projects": ["Redesign a screen of an app you use", "Clickable prototype in Figma", "Simple design system"],
     "difficulty": "Beginner", "learning": "Quick to start with free tools; taste and user research take time.",
     "future_opportunities": ["Product designer", "UX researcher", "Front-end designer-developer"]},
    {"title": "Cybersecurity Analyst", "areas": ["Security", "Cloud & DevOps"],
     "description": "Protects systems and data by finding weaknesses, watching for attacks and responding to incidents.",
     "simple": "You think like an attacker so you can protect people and systems.",
     "technical_skills": ["Networking", "Linux", "Python", "Cloud basics", "Git"],
     "soft_skills": ["Critical Thinking", "Problem Solving", "Communication", "Time Management"],
     "beginner_projects": ["Home lab with a virtual machine", "Network traffic analysis", "Beginner capture-the-flag challenges"],
     "difficulty": "Intermediate", "learning": "Strong fundamentals in networks and operating systems come first.",
     "future_opportunities": ["Security operations (SOC) analyst", "Penetration tester", "Cloud security specialist"]},
    {"title": "Digital Marketing Specialist", "areas": ["Business & Marketing", "Design & Creativity"],
     "description": "Plans and runs online campaigns across search, social media and email, then measures what works.",
     "simple": "You help the right people find a product, and prove it with data.",
     "technical_skills": ["Excel", "Data Visualization", "HTML/CSS", "Statistics"],
     "soft_skills": ["Communication", "Creativity", "Writing", "Public Speaking"],
     "beginner_projects": ["Mock campaign for a local business", "Content calendar for a month", "Analyse a social media account"],
     "difficulty": "Beginner", "learning": "Easy to start; depth comes from running real campaigns and reading results.",
     "future_opportunities": ["Growth or performance marketer", "Brand or content strategist", "Marketing analyst"]},
]


def _owned(skill, owned):
    from services.analysis import has_skill
    return has_skill(skill, owned)


def fallback_recommendations(profile):
    areas = set(profile["areas_of_interest"])
    tech, soft = profile["technical_skills"], profile["non_technical_skills"]
    scored = []
    for c in CAREERS:
        a = sorted(areas & set(c["areas"]))
        t = [s for s in c["technical_skills"] if _owned(s, tech)]
        so = [s for s in c["soft_skills"] if _owned(s, soft)]
        scored.append((len(a) * 5 + len(t) + len(so), c, a, t, so))
    scored.sort(key=lambda x: -x[0])
    out = []
    for _, c, a, t, so in scored[:3]:
        parts = []
        if a:
            parts.append("you are interested in " + ", ".join(a))
        if t:
            parts.append("you already know " + ", ".join(t))
        if so:
            parts.append("your " + ", ".join(so) + " will help")
        why = ("This could suit you because " + "; ".join(parts) + "."
               if parts else "A beginner-friendly path worth exploring while you discover your interests.")
        rec = {k: c[k] for k in ("title", "description", "technical_skills", "soft_skills",
                                 "beginner_projects", "difficulty", "future_opportunities")}
        rec["why_match"] = why
        out.append(rec)
    return out


def fallback_roadmap(profile, career):
    from services.analysis import has_skill
    req = career.get("technical_skills") or ["Fundamentals"]
    owned = profile["technical_skills"]
    focus = [s for s in req if not has_skill(s, owned)] or req
    style = profile.get("learning_style", "")[:4]
    res_map = {"Visu": "Beginner video course on {s} (search a free MOOC or YouTube playlist)",
               "Read": "Official documentation or a beginner book on {s}",
               "Hand": "Interactive practice exercises for {s}",
               "Soci": "A study group or online community session on {s}"}
    res = res_map.get(style, "Beginner tutorial on {s}")
    project = career.get("beginner_projects") or ["A small portfolio project"]
    soft = career.get("soft_skills") or ["Communication"]
    weeks, seen = [], set()
    for w in range(1, 9):
        s = focus[min((w - 1) * len(focus) // 8, len(focus) - 1)]
        verb = "Practise" if s in seen else "Learn"
        seen.add(s)
        weeks.append({"week": w, "title": f"{verb} {s}",
                      "topics": [f"{s} fundamentals", f"Key concepts and common mistakes in {s}", f"How {s} is used as a {career['title']}"],
                      "skills": [s, soft[(w - 1) % len(soft)]],
                      "exercises": [f"Complete 3 small {s} exercises", f"Explain one {s} concept in your own words"],
                      "mini_project": f"Small {s} task: {project[(w - 1) % len(project)]} (part {w % 3 + 1})",
                      "resources": [res.format(s=s), f"Notes or cheat sheet you write yourself for {s}"],
                      "milestone": f"You can do a simple task with {s} without copying a tutorial."})
    tail = [
        ("Plan your main project", ["Pick the project and define its scope", "Break it into small tasks", "Set up your tools"],
         f"Chosen project: {project[0]}", "A written project plan with 5-8 tasks."),
        ("Build your main project", ["Build the core features", "Test and fix problems", "Ask someone for feedback"],
         f"Working version of: {project[0]}", "A project that runs and that you can demo."),
        ("Portfolio and sharing", ["Write a clear project description", "Publish code on GitHub or a portfolio page", "Practise a 2-minute explanation"],
         "Portfolio page with your best project", "Your project is shared and explained in plain language."),
        ("Review and next steps", ["Review what you learned", "List the skills still missing", "Choose your next 3 months of learning"],
         "One-page personal learning plan", "A clear plan for what to learn next."),
    ]
    for i, (title, topics, proj, mile) in enumerate(tail, start=9):
        weeks.append({"week": i, "title": title, "topics": topics, "skills": [focus[0], soft[0]],
                      "exercises": ["Ask a friend or mentor to review your progress", "Update your notes with what you learned"],
                      "mini_project": proj, "resources": ["Your own notes from weeks 1-8", "Documentation for the tools you used"],
                      "milestone": mile})
    return weeks
