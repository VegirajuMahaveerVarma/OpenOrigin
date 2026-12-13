"""In-memory provenance graph: artifact -> event -> artifact, always acyclic."""

from __future__ import annotations

from collections.abc import Collection, Iterable

import networkx as nx

from openorigin.exceptions import CycleError
from openorigin.schemas import TransformationEvent, TransformationType


class ProvenanceGraph:
    """A bipartite directed graph of artifacts and transformation events."""

    def __init__(self, events: Iterable[TransformationEvent] = ()) -> None:
        self._graph: nx.DiGraph = nx.DiGraph()
        self._events: dict[str, TransformationEvent] = {}
        for event in events:
            self.add_event(event)

    def add_event(self, event: TransformationEvent) -> None:
        if self.would_create_cycle(event.inputs, event.outputs):
            raise CycleError(
                "This relationship would make an artifact its own ancestor. Note that "
                "identical content always has the same artifact ID."
            )
        self._events[event.id] = event
        self._graph.add_node(event.id)
        self._graph.add_edges_from((source, event.id) for source in event.inputs)
        self._graph.add_edges_from((event.id, target) for target in event.outputs)

    def would_create_cycle(self, inputs: Collection[str], outputs: Collection[str]) -> bool:
        if set(inputs) & set(outputs):
            return True
        downstream: set[str] = set()
        for output in outputs:
            downstream |= self._reachable(output)
        return bool(downstream & set(inputs))

    def ancestors(self, artifact_id: str) -> set[str]:
        """IDs of every artifact this one was derived from, directly or indirectly."""
        if artifact_id not in self._graph:
            return set()
        return nx.ancestors(self._graph, artifact_id) - self._events.keys()

    def descendants(self, artifact_id: str) -> set[str]:
        """IDs of every artifact derived from this one, directly or indirectly."""
        return self._reachable(artifact_id) - self._events.keys()

    def lineage_events(self, artifact_id: str) -> list[TransformationEvent]:
        """Events that led to an artifact, plus evaluations of it."""
        if artifact_id not in self._graph:
            return []
        nodes = nx.ancestors(self._graph, artifact_id)
        nodes |= {
            n
            for n in self._graph.successors(artifact_id)
            if self._events[n].event_type == TransformationType.EVALUATION
        }
        return self._ordered(nodes)

    def downstream_events(self, artifact_id: str) -> list[TransformationEvent]:
        """Every event that consumed this artifact or anything derived from it."""
        return self._ordered(self._reachable(artifact_id))

    def _reachable(self, node: str) -> set[str]:
        return nx.descendants(self._graph, node) if node in self._graph else set()

    def _ordered(self, nodes: set[str]) -> list[TransformationEvent]:
        """Select events from ``nodes`` in causal order, oldest record first on ties."""

        def key(node: str) -> str:
            event = self._events.get(node)
            return f"{event.recorded_at.isoformat()} {node}" if event else node

        ordered = nx.lexicographical_topological_sort(self._graph, key=key)
        return [self._events[n] for n in ordered if n in nodes and n in self._events]
