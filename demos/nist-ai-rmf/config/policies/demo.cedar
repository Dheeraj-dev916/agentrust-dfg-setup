// NIST AI RMF demo: tool-level authorization.

// Permit access to public research documents.
permit(
    principal,
    action == Action::"SearchPublicDocuments",
    resource == Resource::"search_public_documents"
);

// Explicitly deny export of restricted records.
forbid(
    principal,
    action == Action::"ExportRestrictedRecords",
    resource == Resource::"export_restricted_records"
);