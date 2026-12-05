"""Offline negative fixtures, not a production isolation verifier."""

from dataclasses import dataclass

import pytest


@dataclass(frozen=True)
class Capability:
    name: str
    source: str
    enabled: bool


def inventory_restricted(
    skills: list[Capability],
    servers: list[Capability],
    model_tools: list[str] | None,
    expected_skills: set[str],
    expected_servers: set[str],
) -> bool:
    def disabled_builtins(items: list[Capability], expected: set[str]) -> bool:
        names = [item.name for item in items]
        return (
            len(names) == len(set(names))
            and set(names) == expected
            and all(
                item.source == "builtin" and item.enabled is False for item in items
            )
        )

    return (
        disabled_builtins(skills, expected_skills)
        and disabled_builtins(servers, expected_servers)
        and model_tools == []
    )


@pytest.mark.parametrize(
    ("skills", "servers", "tools"),
    [
        ([Capability("known", "builtin", True)], [], []),
        (
            [Capability("known", "builtin", False)],
            [Capability("extra", "user", True)],
            [],
        ),
        ([Capability("known", "builtin", False)], [], ["shell"]),
        ([Capability("known", "project", False)], [], []),
        ([Capability("known", "builtin", False)], [], None),
        ([Capability("known", "builtin", False)] * 2, [], []),
    ],
)
def test_unexpected_or_unverified_capability_fails_closed(
    skills: list[Capability], servers: list[Capability], tools: list[str] | None
) -> None:
    assert not inventory_restricted(skills, servers, tools, {"known"}, set())


def test_disabled_known_inventory_and_empty_model_tools_fixture() -> None:
    assert inventory_restricted(
        [Capability("known", "builtin", False)],
        [Capability("known-server", "builtin", False)],
        [],
        {"known"},
        {"known-server"},
    )
