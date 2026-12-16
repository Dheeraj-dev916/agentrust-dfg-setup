from cmcp_runtime.policy.cedar import CedarBackend

policy_path = "config/policies/demo.cedar"

with open(policy_path, encoding="utf-8") as file:
    policy_content = file.read()

backend = CedarBackend(policy_content=policy_content)

test_cases = [
    {
        "name": "Public document search",
        "context": {
            "agent_id": 'Agent::"research-agent"',
            "tool_name": "search_public_documents",
            "resource": "search_public_documents"
        },
        "expected": True
    },
    {
        "name": "Restricted record export",
        "context": {
            "agent_id": 'Agent::"research-agent"',
            "tool_name": "export_restricted_records",
            "resource": "export_restricted_records"
        },
        "expected": False
    }
]

for test in test_cases:
    result = backend.evaluate(test["context"])

    passed = result.allowed == test["expected"]

    print(f'\nTest: {test["name"]}')
    print(f'Expected allowed: {test["expected"]}')
    print(f'Actual allowed:   {result.allowed}')
    print(f'Reason:           {result.reason}')
    print(f'Result:           {"PASS" if passed else "FAIL"}')

    if result.error:
        print(f'Error:            {result.error}')

    if not passed:
        raise SystemExit(1)

print("\nAll Cedar authorization tests passed.")
