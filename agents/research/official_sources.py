
"""Curated public documentation discovery."""

import re

CATALOG = {
    "python": [
        "https://docs.python.org/3/tutorial/controlflow.html",
        "https://docs.python.org/3/reference/simple_stmts.html",
    ],
    "docker": [
        "https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/",
        "https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-an-image/",
    ],
    "kubernetes": [
        "https://kubernetes.io/docs/concepts/overview/",
        "https://kubernetes.io/docs/concepts/workloads/pods/",
    ],
    "git": [
        "https://git-scm.com/docs",
        "https://git-scm.com/book/en/v2",
    ],
    "linux": [
        "https://docs.kernel.org/",
        "https://man7.org/linux/man-pages/",
    ],
    "virtual machine": [
        "https://learn.microsoft.com/en-us/virtualization/hyper-v-on-windows/about/",
    ],
}

def official_search(question):
    question = question.casefold()

    results = []

    for topic, urls in CATALOG.items():
        if re.search(
            r"\b" + re.escape(topic) + r"s?\b",
            question,
        ):
            results.extend(urls)

    return list(dict.fromkeys(results))[:4]
