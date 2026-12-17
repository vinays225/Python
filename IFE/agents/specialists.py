from dataclasses import dataclass


@dataclass
class Finding:
    agent: str
    severity: str
    summary: str


class ForensicAgent:
    def __init__(self, name: str, keywords: tuple[str, ...]): self.name, self.keywords = name, keywords
    def analyze(self, text: str) -> list[Finding]:
        lowered = text.lower()
        return [Finding(self.name, "P2" if word in {"deadlock", "outofmemory", "breach"} else "P3", f"Detected {word}") for word in self.keywords if word in lowered]


AGENTS = {
    "log": ForensicAgent("log", ("exception", "timeout", "error")),
    "heap": ForensicAgent("heap", ("outofmemory", "leak", "retained")),
    "thread": ForensicAgent("thread", ("deadlock", "blocked", "contention")),
    "metrics": ForensicAgent("metrics", ("spike", "saturation", "latency")),
    "advisor": ForensicAgent("advisor", ("root cause",)),
    "triage": ForensicAgent("triage", ()),
    "threat_intel": ForensicAgent("threat_intel", ("breach", "malware", "ioc")),
}

