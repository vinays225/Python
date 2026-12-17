from agents.specialists import AGENTS, Finding


ROUTING = {"log": ["log", "advisor"], "heap": ["heap", "advisor"], "thread": ["thread", "advisor"], "metrics": ["metrics", "advisor"], "gc": ["log", "metrics", "advisor"], "codebase": ["triage", "threat_intel", "advisor"]}


def select_agents(artifact_type: str): return [AGENTS[name] for name in ROUTING.get(artifact_type, ["triage", "advisor"])]


def analyze(artifact_type: str, text: str) -> list[Finding]:
    return [finding for agent in select_agents(artifact_type) for finding in agent.analyze(text)]

