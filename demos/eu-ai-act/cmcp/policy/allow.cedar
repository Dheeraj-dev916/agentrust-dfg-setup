// Copied from the startup-tpm quickstart in agentrust-io/integrations
// (Apache License 2.0). Demo only: this policy permits every tool call.
// Replace it with your own rules before any real use.

// Rule 1: Permit any principal to call any tool.
permit (
  principal,
  action == Action::"tool_call",
  resource
);

// Rule 2: Catch-all permit for any other action type.
permit (
  principal,
  action,
  resource
);
