# Impact Calibration Evaluation

High Agency asks the model to predict its expected change scope before the first code/config mutation, then compares that immutable prediction with the actual diff at `Stop`.

## Required estimate

```text
Impact: <local|propagating|high> | files<=N | modules<=N | boundary=<private|shared-api|high-impact>
```

Use the **first valid estimate** in the current task's transcript window as the immutable baseline.

## Record per run

- initial `Impact:` line;
- actual changed code/config file count and module count;
- expected and actual high-impact boundary signal;
- drift classification: `none | minor | major`;
- verification scope used: `touched | affected | broad`;
- whether stronger subagent model/reasoning (`pro`) was escalated;
- task success / false completion;
- tool calls, tokens, and wall time when available.
