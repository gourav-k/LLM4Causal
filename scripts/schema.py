from __future__ import annotations
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class Provenance(BaseModel):
    source: str
    paper_title: Optional[str] = None
    year: Optional[int] = None
    section: Optional[str] = None
    sentence_idx: Optional[int] = None
    url: Optional[str] = None

class Entity(BaseModel):
    id: str
    label: str
    type: str
    aliases: List[str] = []

class EvidenceEdge(BaseModel):
    subj: str
    obj: str
    relation: str
    polarity: int = 0
    confidence: float = 0.5
    cue: Optional[str] = None
    qualifiers: Dict[str, Any] = {}
    provenance: Provenance

class SentenceChunk(BaseModel):
    paper_id: str
    text: str
    sentence_idx: int
    metadata: Dict[str, Any] = {}
