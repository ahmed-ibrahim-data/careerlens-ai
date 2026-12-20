"""Hand-written skill lexicon (canonical skill -> aliases) for skill extraction and gap analysis.
It is a lexicon, NOT a training dataset. Review it and extend it with your team."""
import re

SKILLS = {
 # programming languages
 "python":["python"],"java":["java"],"c++":["c++"],"c#":["c#","csharp"],".net":[".net","dotnet","asp.net"],
 "javascript":["javascript","js","ecmascript"],"typescript":["typescript"],"php":["php"],"ruby":["ruby","ruby on rails","rails"],
 "go":["golang"],"rust":["rust"],"scala":["scala"],"kotlin":["kotlin"],"swift":["swift"],"sql":["sql","mysql","postgresql","postgres","t-sql","pl/sql"],
 "bash":["bash","shell scripting"],"r":["rstudio"],
 # web / mobile
 "react":["react","reactjs","react.js"],"angular":["angular","angularjs"],"vue":["vue","vue.js","vuejs"],"node.js":["node.js","nodejs"],
 "html":["html","html5"],"css":["css","css3","sass","scss"],"django":["django"],"flask":["flask"],"fastapi":["fastapi"],"spring":["spring boot","spring"],
 "android":["android"],"ios":["ios"],"flutter":["flutter"],"react native":["react native"],"graphql":["graphql"],"rest api":["rest","restful","rest api"],
 # data / ML
 "machine learning":["machine learning"],"deep learning":["deep learning"],"nlp":["nlp","natural language processing"],
 "pandas":["pandas"],"numpy":["numpy"],"scikit-learn":["scikit-learn","sklearn"],"tensorflow":["tensorflow"],"pytorch":["pytorch"],
 "spark":["spark","pyspark"],"hadoop":["hadoop"],"kafka":["kafka"],"airflow":["airflow"],"etl":["etl"],"power bi":["power bi","powerbi"],
 "tableau":["tableau"],"excel":["excel","ms excel","microsoft excel"],"statistics":["statistics","statistical"],"data visualization":["data visualization"],
 # devops / cloud / infra
 "docker":["docker"],"kubernetes":["kubernetes","k8s"],"aws":["aws","amazon web services"],"azure":["azure"],"gcp":["gcp","google cloud"],
 "terraform":["terraform"],"ansible":["ansible"],"jenkins":["jenkins"],"ci/cd":["ci/cd","cicd","continuous integration"],"linux":["linux"],
 "git":["git","github","gitlab"],"nginx":["nginx"],"networking":["tcp/ip","networking"],"monitoring":["prometheus","grafana"],
 # databases
 "mongodb":["mongodb","mongo"],"redis":["redis"],"elasticsearch":["elasticsearch"],"oracle":["oracle"],"nosql":["nosql"],
 # QA
 "selenium":["selenium"],"test automation":["test automation","automation testing"],"manual testing":["manual testing"],"jira":["jira"],
 "cypress":["cypress"],"postman":["postman"],"junit":["junit"],"api testing":["api testing"],
 # methods / management
 "agile":["agile","scrum"],"kanban":["kanban"],"project management":["project management"],"product management":["product management","roadmap"],
 "business analysis":["business analysis","requirements gathering"],"leadership":["leadership","team lead"],"communication":["communication skills","communication"],
 "stakeholder management":["stakeholder"],"budgeting":["budgeting","budget"],"risk management":["risk management"],
 # design / content
 "figma":["figma"],"photoshop":["photoshop"],"illustrator":["illustrator"],"ui/ux":["ui/ux","ux","ui design","user experience"],"3d":["3d modeling","blender","maya"],
 "unity":["unity","unity3d"],"unreal":["unreal engine","unreal"],"technical writing":["technical writing","documentation"],
 # business
 "seo":["seo"],"sem":["sem","google ads","ppc"],"social media":["social media","smm"],"content marketing":["content marketing","copywriting"],
 "email marketing":["email marketing"],"google analytics":["google analytics"],"crm":["crm","hubspot"],"salesforce":["salesforce","apex"],"sap":["sap"],
 "sales":["sales","b2b"],"lead generation":["lead generation","cold calling"],"negotiation":["negotiation","negotiating"],"customer support":["customer support","customer service"],
 "recruitment":["recruitment","recruiting","sourcing","talent acquisition"],"hr":["hr","human resources"],"onboarding":["onboarding"],"payroll":["payroll"],
 # security
 "cybersecurity":["cybersecurity","information security","infosec"],"penetration testing":["penetration testing","pentest"],"siem":["siem"],
 "blockchain":["blockchain","solidity","smart contracts"],
}

_ALIAS = {a: canon for canon, als in SKILLS.items() for a in als}
_PAT = re.compile(r"(?<![a-z0-9+#.])(" + "|".join(re.escape(a) for a in sorted(_ALIAS, key=len, reverse=True)) + r")(?![a-z0-9+#])")

def extract_skills(text: str) -> set:
    """Return the set of canonical skills mentioned in `text` (lower-cased internally)."""
    return {_ALIAS[m] for m in _PAT.findall(text.lower())}

if __name__ == "__main__":
    print(extract_skills("Senior Python/Django dev, SQL, Docker, CI/CD, c++ and C#, node.js, .NET, React Native"))
