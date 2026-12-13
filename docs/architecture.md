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
	clarification_failed(clarification_failed)
	plan_search(plan_search)
	approve_plan(approve_plan)
	fetch_postings(fetch_postings)
	broaden_search(broaden_search)
	analyse_market(analyse_market)
	write_brief(write_brief)
	load_memory(load_memory)
	save_memory(save_memory)
	sequential_skills(sequential_skills)
	skill_worker(skill_worker)
	aggregate_skills(aggregate_skills)
	finalize_analysis(finalize_analysis)
	__end__([<p>__end__</p>]):::last
	__start__ --> load_memory;
	aggregate_skills --> finalize_analysis;
	analyse_market -.-> sequential_skills;
	analyse_market -.-> skill_worker;
	approve_plan --> fetch_postings;
	broaden_search --> fetch_postings;
	clarify_user -.-> clarification_failed;
	clarify_user -.-> plan_search;
	fetch_postings -.-> analyse_market;
	fetch_postings -.-> broaden_search;
	finalize_analysis --> write_brief;
	intake -.-> clarify_user;
	intake -.-> plan_search;
	load_memory --> intake;
	plan_search --> approve_plan;
	sequential_skills --> finalize_analysis;
	skill_worker --> aggregate_skills;
	write_brief --> save_memory;
	clarification_failed --> __end__;
	save_memory --> __end__;
	clarify_user -.-> clarify_user;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
