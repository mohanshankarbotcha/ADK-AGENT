from __future__ import annotations

from student_assistant.agent import root_agent


def test_root_agent_has_three_specialists() -> None:
    sub_agent_names = {agent.name for agent in root_agent.sub_agents}

    assert root_agent.name == "manager_agent"
    assert sub_agent_names == {"study_agent", "task_agent", "utility_agent"}

