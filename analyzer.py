import re

def analyze_skills(candidate_skills, job_description):

    candidate_skills = candidate_skills.lower()
    job_description = job_description.lower()

    skills_list = [
        "python",
        "java",
        "sql",
        "mysql",
        "html",
        "css",
        "javascript",
        "flask",
        "django",
        "machine learning",
        "data analysis",
        "git",
        "excel",
        "power bi",
        "rest api"
    ]

    matched_skills = []
    missing_skills = []

    for skill in skills_list:

        pattern = r'\b' + re.escape(skill) + r'\b'

        candidate_has_skill = re.search(pattern, candidate_skills)
        job_requires_skill = re.search(pattern, job_description)

        if candidate_has_skill and job_requires_skill:
            matched_skills.append(skill)

        elif job_requires_skill:
            missing_skills.append(skill)

    required_skills = matched_skills + missing_skills

    if required_skills:
        percentage = (len(matched_skills) / len(required_skills)) * 100
    else:
        percentage = 0

    return matched_skills, missing_skills, round(percentage, 2)


# Learning Recommendations

def get_recommendations(missing_skills):

    learning_resources = {

        "python": "Learn Python basics, functions and OOP.",
        "java": "Learn Core Java and Object-Oriented Programming.",
        "sql": "Practice SQL queries, joins and database operations.",
        "mysql": "Learn MySQL database management.",
        "html": "Learn HTML tags, forms and webpage structure.",
        "css": "Learn CSS layouts, Flexbox and responsive design.",
        "javascript": "Learn JavaScript fundamentals and DOM manipulation.",
        "flask": "Learn Flask routing, templates and backend development.",
        "django": "Learn Django models, views and templates.",
        "machine learning": "Learn Python, NumPy, Pandas and ML algorithms.",
        "data analysis": "Learn Pandas, NumPy and data visualization.",
        "git": "Learn Git commands and GitHub workflows.",
        "excel": "Learn Excel formulas, charts and data analysis.",
        "power bi": "Learn Power BI dashboards and data visualization.",
        "rest api": "Learn REST API concepts and API development."
    }

    recommendations = []

    for skill in missing_skills:

        if skill in learning_resources:
            recommendations.append(learning_resources[skill])

    return recommendations