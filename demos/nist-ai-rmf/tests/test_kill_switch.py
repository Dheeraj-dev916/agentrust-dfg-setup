from cmcp_runtime.config import KillSwitchConfig
from cmcp_runtime.kill_switch import (
    KillSwitchBlockStore,
    KillSwitchEvaluator,
)


def test_manual_block_persists_and_can_be_unblocked(tmp_path):
    db_path = tmp_path / "kill_switch.db"
    agent_id = "spiffe://agentrust-demo.local/agent/test-agent"

    store = KillSwitchBlockStore(db_path)
    evaluator = KillSwitchEvaluator(
        KillSwitchConfig(enabled=True),
        store=store,
    )

    # Operator manually blocks the identity.
    evaluator.block(agent_id, reason="operator_test")
    assert evaluator.is_blocked(agent_id)

    # Open another store against the same database.
    # This simulates another process or a gateway restart.
    second_store = KillSwitchBlockStore(db_path)
    assert second_store.is_blocked(agent_id)

    # Operator explicitly unblocks the identity.
    assert evaluator.unblock(agent_id) is True
    assert second_store.is_blocked(agent_id) is False

    store._conn.close()
    second_store._conn.close()


def test_automatic_trip_when_deny_rate_threshold_is_reached(tmp_path):
    agent_id = "spiffe://agentrust-demo.local/agent/automatic-test"

    store = KillSwitchBlockStore(tmp_path / "automatic.db")
    evaluator = KillSwitchEvaluator(
        KillSwitchConfig(
            enabled=True,
            window_seconds=300,
            deny_rate_threshold=0.75,
            min_calls=4,
        ),
        store=store,
    )

    # 3 denied calls out of 4 = 75% deny rate.
    evaluator.record_calls(agent_id, allowed=1, denied=3)

    assert evaluator.evaluate(agent_id) is True
    assert evaluator.is_blocked(agent_id)

    store._conn.close()


def test_disabled_kill_switch_does_not_trip(tmp_path):
    agent_id = "spiffe://agentrust-demo.local/agent/disabled-test"

    store = KillSwitchBlockStore(tmp_path / "disabled.db")
    evaluator = KillSwitchEvaluator(
        KillSwitchConfig(
            enabled=False,
            deny_rate_threshold=0.5,
            min_calls=2,
        ),
        store=store,
    )

    evaluator.record_calls(agent_id, allowed=0, denied=2)

    assert evaluator.evaluate(agent_id) is False
    assert evaluator.is_blocked(agent_id) is False

    store._conn.close()
