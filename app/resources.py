"""Official learning resources for skills (keys are the canonical skill names of ml/skills.py)."""
LINKS = {
 "python": "https://docs.python.org/3/tutorial/", "java": "https://dev.java/learn/", "c++": "https://isocpp.org/get-started",
 "c#": "https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/", ".net": "https://dotnet.microsoft.com/en-us/learn",
 "javascript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript", "typescript": "https://www.typescriptlang.org/docs/",
 "php": "https://www.php.net/manual/en/getting-started.php", "ruby": "https://www.ruby-lang.org/en/documentation/", "go": "https://go.dev/doc/tutorial/",
 "rust": "https://doc.rust-lang.org/book/", "scala": "https://docs.scala-lang.org/", "kotlin": "https://kotlinlang.org/docs/getting-started.html",
 "swift": "https://www.swift.org/getting-started/", "sql": "https://www.postgresql.org/docs/current/tutorial.html", "bash": "https://www.gnu.org/software/bash/manual/",
 "react": "https://react.dev/learn", "angular": "https://angular.dev/", "vue": "https://vuejs.org/guide/introduction.html", "node.js": "https://nodejs.org/en/learn",
 "html": "https://developer.mozilla.org/en-US/docs/Web/HTML", "css": "https://developer.mozilla.org/en-US/docs/Web/CSS",
 "django": "https://docs.djangoproject.com/en/stable/intro/tutorial01/", "flask": "https://flask.palletsprojects.com/en/stable/tutorial/",
 "fastapi": "https://fastapi.tiangolo.com/tutorial/", "spring": "https://spring.io/guides", "android": "https://developer.android.com/courses",
 "ios": "https://developer.apple.com/tutorials/swiftui", "flutter": "https://docs.flutter.dev/get-started", "react native": "https://reactnative.dev/docs/getting-started",
 "graphql": "https://graphql.org/learn/", "machine learning": "https://scikit-learn.org/stable/getting_started.html", "deep learning": "https://pytorch.org/tutorials/",
 "nlp": "https://huggingface.co/learn/nlp-course", "pandas": "https://pandas.pydata.org/docs/getting_started/index.html",
 "numpy": "https://numpy.org/doc/stable/user/absolute_beginners.html", "scikit-learn": "https://scikit-learn.org/stable/getting_started.html",
 "tensorflow": "https://www.tensorflow.org/tutorials", "pytorch": "https://pytorch.org/tutorials/", "spark": "https://spark.apache.org/docs/latest/quick-start.html",
 "hadoop": "https://hadoop.apache.org/docs/stable/", "kafka": "https://kafka.apache.org/quickstart",
 "airflow": "https://airflow.apache.org/docs/apache-airflow/stable/tutorial/index.html", "power bi": "https://learn.microsoft.com/en-us/power-bi/fundamentals/",
 "tableau": "https://www.tableau.com/learn/training", "excel": "https://support.microsoft.com/en-us/excel", "docker": "https://docs.docker.com/get-started/",
 "kubernetes": "https://kubernetes.io/docs/tutorials/", "aws": "https://aws.amazon.com/getting-started/", "azure": "https://learn.microsoft.com/en-us/azure/",
 "gcp": "https://cloud.google.com/docs", "terraform": "https://developer.hashicorp.com/terraform/tutorials",
 "ansible": "https://docs.ansible.com/ansible/latest/getting_started/index.html", "jenkins": "https://www.jenkins.io/doc/tutorials/", "ci/cd": "https://docs.github.com/en/actions",
 "git": "https://git-scm.com/doc", "mongodb": "https://www.mongodb.com/docs/manual/tutorial/getting-started/", "redis": "https://redis.io/docs/latest/get-started/",
 "elasticsearch": "https://www.elastic.co/guide/en/elasticsearch/reference/current/getting-started.html", "selenium": "https://www.selenium.dev/documentation/",
 "postman": "https://learning.postman.com/docs/getting-started/overview/", "cypress": "https://docs.cypress.io/", "jira": "https://www.atlassian.com/software/jira/guides",
 "agile": "https://agilemanifesto.org/", "figma": "https://help.figma.com/", "seo": "https://developers.google.com/search/docs/fundamentals/seo-starter-guide",
 "google analytics": "https://support.google.com/analytics", "salesforce": "https://trailhead.salesforce.com/", "sap": "https://learning.sap.com/",
 "unity": "https://learn.unity.com/", "blockchain": "https://ethereum.org/en/developers/docs/",
}

def links_for(skills) -> dict:
    return {s: LINKS[s] for s in sorted(set(skills)) if s in LINKS}
