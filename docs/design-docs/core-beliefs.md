# Core beliefs

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

| Rule | Enforcement |
|---|---|
| One user message produces one application-level provider invocation, without an application loop. | T-07 unit test |
| Restriction claims must distinguish CLI permission controls from operating-system isolation and model request count. | T-05 review and T-08 release gate |
| No prompt, response, credential, or model reasoning in logs. | T-03 tests and review |
| External process output is validated before use; errors are explicit. | T-07 tests |
| Dependency direction follows the architecture. | T-02 architecture check |
| Secrets are not committed; `TODO` names a debt ID. | T-02 static check |
| New dependencies require a plan decision. | Plan review |
