
=== A. Open-ended prompt (default sampling, 10 runs, max_tokens=1000) ===
distinct answers: 10 / 10
stop reasons: {'end_turn': 10}
avg tokens in/out: 48 / 296
  [1x] The first thing Contoso should migrate is its **source code repositories**, after inventorying them and setting up user identities and access in GitHub, because pipelines and other assets depend on that code.
  [1x] The first thing Contoso should migrate is a small, low-risk pilot repository, using GitHub Enterprise Importer after its GitHub organization and identity setup are in place.
  [1x] The first thing Contoso should migrate is their source code repositories, since they're the foundation that pipelines, work items, and other artifacts depend on.
  [1x] Contoso should first migrate its source code repositories, starting with a small pilot set of non-critical repos, after inventorying the Azure DevOps projects and setting up the GitHub organization and identity configuration.

=== B. Constrained to 4 choices (default sampling, 10 runs, max_tokens=1000) ===
distinct answers: 1 / 10
stop reasons: {'end_turn': 10}
avg tokens in/out: 78 / 6
  [10x] repositories
