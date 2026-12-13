
// ISO 42001 customer-support demonstration.
// Principle of least privilege.

// Rule 1: Allow the customer-support workflow
// to retrieve fictional order status information.
permit (
    principal,
    action,
    resource == Resource::"orders.get_status"
) when {
    context.workflow_id == "demo-agent"
};

// Rule 2: Explicitly prohibit access to customer contacts.
forbid (
    principal,
    action,
    resource == Resource::"salesforce.contacts"
);

// All other requests are denied by default.

