# Agent Architecture

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	intake(intake)
	clarify_user(clarify_user)
	plan_search(plan_search)
	fetch_postings(fetch_postings)
	broaden_search(broaden_search)
	analyse_market(analyse_market)
	write_brief(write_brief)
	clarification_failed(clarification_failed)
	__end__([<p>__end__</p>]):::last
	__start__ --> intake;
	analyse_market --> write_brief;
	broaden_search --> fetch_postings;
	clarify_user -.-> clarification_failed;
	clarify_user -.-> plan_search;
	fetch_postings -.-> analyse_market;
	fetch_postings -.-> broaden_search;
	intake -.-> clarify_user;
	intake -.-> plan_search;
	plan_search --> fetch_postings;
	clarification_failed --> __end__;
	write_brief --> __end__;
	clarify_user -.-> clarify_user;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
