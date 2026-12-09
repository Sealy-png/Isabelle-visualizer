from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

csv.field_size_limit(10**9)

# Manual group whose definitions win when a concept is defined in several sections.
REFERENCE_GROUP = "Isabelle Reference Manuals"
ROLES = ("defined", "referenced", "mentioned")
_CONCEPT_RE = re.compile(r"^([A-Za-z_]+)(?:\(([^)]*)\))?:(.*)$")


def _split(cell: str) -> list[str]:
    return [x for x in cell.split(";") if x]


@dataclass(frozen=True, order=True)
class ConceptKey:
    """Identity of a concept, e.g. tool:build or command(ZF):inductive."""
    kind: str                      # tool, command, method, setting, ML, ...
    name: str                      # build, inductive, ...
    qualifier: str | None = None   # HOL/ZF/FOL, Pure, inner, global, local; None if absent

    @classmethod
    def parse(cls, s: str) -> "ConceptKey":
        kind, qual, name = _CONCEPT_RE.match(s).groups()
        return cls(kind, name, qual or None)

    def __str__(self) -> str:
        q = f"({self.qualifier})" if self.qualifier else ""
        return f"{self.kind}{q}:{self.name}"


@dataclass
class Section:
    id: str
    parent: str | None
    manual: str
    manual_title: str
    manual_group: str
    part: str
    chapter: str
    number: str
    level: int                     # 0 part/intro, 1 chapter, 2 section, 3 subsection, ...
    kind: str
    title: str
    heading_path: str
    order: int                     # global reading order across all manuals
    sources: list[str]
    word_count: int
    labels: list[str]
    links_out: list[str]           # section ids
    links_unresolved: list[str]
    index_keywords: list[str]
    index_primary: list[str]
    defined: list[ConceptKey]
    referenced: list[ConceptKey]
    mentioned: list[ConceptKey]
    formal_refs: list[tuple[str, str]]       # (kind, name)
    formal_defined: list[tuple[str, str]]
    formal_commands: dict[str, int]          # command -> number of uses
    citations: list[str]
    urls: list[str]
    # Text columns (text_prose, text, formal_text) are deliberately not loaded: look them
    # up in the CSV by section id when needed, e.g. via csv.DictReader on "section_id".
    children: list[str] = field(default_factory=list)

    def concepts(self, role: str | None = None) -> list[ConceptKey]:
        """Concepts in this section; role is 'defined', 'referenced', 'mentioned' or None (all)."""
        if role:
            return getattr(self, role)
        return self.defined + self.referenced + self.mentioned

    @classmethod
    def from_row(cls, r: dict[str, str]) -> "Section":
        pairs = lambda c: [tuple(x.split(":", 1)) for x in _split(r[c])]
        return cls(
            id=r["section_id"], parent=r["parent_id"] or None,
            manual=r["manual"], manual_title=r["manual_title"], manual_group=r["manual_group"],
            part=r["part"], chapter=r["chapter"], number=r["number"],
            level=int(r["level"]), kind=r["kind"], title=r["title"],
            heading_path=r["heading_path"], order=int(r["order"]),
            sources=_split(r["sources"]), word_count=int(r["word_count"] or 0),
            labels=_split(r["labels"]), links_out=_split(r["links_out"]),
            links_unresolved=_split(r["links_unresolved"]),
            index_keywords=_split(r["index_keywords"]), index_primary=_split(r["index_primary"]),
            **{role: [ConceptKey.parse(x) for x in _split(r[f"concepts_{role}"])] for role in ROLES},
            formal_refs=pairs("formal_refs"), formal_defined=pairs("formal_defined"),
            formal_commands={k: int(v) for k, v in (x.rsplit(":", 1) for x in _split(r["formal_commands"]))},
            citations=_split(r["citations"]), urls=_split(r["urls"]),
        )


@dataclass
class Concept:
    key: ConceptKey
    defined_in: list[str] = field(default_factory=list)      # section ids, reading order
    referenced_in: list[str] = field(default_factory=list)
    mentioned_in: list[str] = field(default_factory=list)
    canonical: str | None = None    # set by Corpus.from_csv: the single defining section

    def sections(self) -> list[str]:
        return list(dict.fromkeys(self.defined_in + self.referenced_in + self.mentioned_in))


@dataclass
class Corpus:
    sections: dict[str, Section]
    concepts: dict[ConceptKey, Concept]

    @classmethod
    def from_csv(cls, csv_path: str | Path) -> "Corpus":
        with open(csv_path, encoding="utf-8", newline="") as fh:
            sections = {s.id: s for s in map(Section.from_row, csv.DictReader(fh))}
        for s in sections.values():
            if s.parent in sections:
                sections[s.parent].children.append(s.id)
        concepts: dict[ConceptKey, Concept] = {}
        for s in sorted(sections.values(), key=lambda s: s.order):
            for role in ROLES:
                for k in getattr(s, role):
                    lst = getattr(concepts.setdefault(k, Concept(k)), f"{role}_in")
                    if s.id not in lst:
                        lst.append(s.id)
        corpus = cls(sections, concepts)
        for c in concepts.values():
            c.canonical = corpus.canonical_definition(c)
        return corpus

    def canonical_definition(self, c: Concept) -> str | None:
        """Single definition -> that one. Several -> reference manuals first, then reading order."""
        if not c.defined_in:
            return None
        return min(c.defined_in, key=lambda s: (self.sections[s].manual_group != REFERENCE_GROUP,
                                                self.sections[s].order))

    def sections_with(self, key: ConceptKey) -> list[Section]:
        return [self.sections[s] for s in self.concepts[key].sections()]

    def subtree(self, section_id: str) -> list[Section]:
        """The section and all its descendants, in reading order."""
        out, todo = [], [section_id]
        while todo:
            s = self.sections[todo.pop()]
            out.append(s)
            todo.extend(reversed(s.children))
        return out
