# Evidence retrieval and tools

Research has two evidence routes. The researcher chooses the route needed for
the claim rather than automatically calling both.

## World Bank statistics

The World Bank specialist uses three tools:

1. `list_indicators_world_bank` browses a curated local catalogue, grouped by
   topic, with units and interpretation hints.
2. `get_country_codes_world_bank` resolves names or codes against the World
   Bank country list. Country lookup and catalogue browsing can run together.
3. `get_indicator_data_world_bank` retrieves selected indicators for countries
   over an inclusive year range.

Results include values, units, missing observations, source URLs and available
provider/methodology metadata. Only catalogue indicators are accepted; the
catalogue is not the entire World Bank API. Missing figures must remain explicit
rather than being filled with estimates.

The `topics`, `country_name`, `indicator_codes` and `country_codes` arguments
must be JSON arrays, even for one item; plain strings and JSON-encoded array
strings are rejected. For UK GDP growth in 2023, browse for the growth indicator,
resolve the United Kingdom to `GBR`, then fetch the selected indicator for 2023.
Related measures for the same countries and period should share one specialist
request rather than one handoff per indicator.

The [catalogue](../agenticfactchecker/tools/utils/world_bank_indicators.json)
is loaded once, indexed by topic and indicator code. Topic descriptions and
validation come from that file; the country list is fetched and cached separately.
An indicator's `source` is a World Bank database ID (`2` means World Development
Indicators), not the name of its original data provider.

The tool module owns pagination. HTTP helpers live in
[tools/common.py](../agenticfactchecker/tools/common.py); API and response
exceptions propagate to the shared runner as explicit tool failures.

Implementation: [world_bank.py](../agenticfactchecker/tools/world_bank.py).

## Web and news

`search_web_news` uses the Web IQ Auto API for current events, documents,
context and evidence outside the statistical catalogue.
It returns evidence text with supporting citation titles, URLs and available
update timestamps. The query can describe a period, but this is not a strict
date filter; an update timestamp is not necessarily a publication date.

Returned evidence is checked with Prompt Shields inside the MCP process before
it reaches the agent. Web IQ uses its API key, while this screening step uses
MCP's own Azure credentials; World Bank retrieval needs neither.
If an instruction attack is detected, the whole search result is quarantined.
See [guardrails](guardrails.md) and
[Docker authentication](configuration-deployment.md#azure-login-inside-docker).

Implementation: [web_news.py](../agenticfactchecker/tools/web_news.py).

## MCP boundary

The [MCP server](../app/mcp.py) exposes the four retrieval tools over
streamable HTTP at `/mcp`. Each specialist discovers only its allowlisted tool
names. Missing required tools cause discovery to fail.

The [MCP client](../agenticfactchecker/mcp/client.py) converts discovered schemas
to OpenAI function definitions, and the adapter invokes tools over the active
session. Research, critic and decision handoffs are local agent-as-tool calls,
not MCP tools.

## Evidence handling

Prompts require source-linked findings with matching countries, units and dates.
They also require explicit caveats for proxies, conflicting reports and missing
data. The critic reviews the supplied report but cannot open its links.
These instructions improve evidence handling; they do not guarantee source
authenticity or eliminate model errors.

Potential future sources include IMF and OECD data; neither is currently
integrated.
