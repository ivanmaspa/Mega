---
name: mosreg-cdz-assistant
description: Use the existing mesh_expressive Mosreg session and configured AI endpoint to solve currently loaded CDZ tasks, review the draft answers, and show the official score returned by the Mosreg server.
---

# Mosreg CDZ assistant skill

This skill describes how to work with the existing Android app implementation. Do not create a second Mosreg authentication client or invent API endpoints: the project already has a native CDZ client.

## Existing implementation

- `data/repository/CdzSolveClient.kt`: accesses `uchebnik.mos.ru` using the app's existing session/cookie bootstrap.
- `feature/cdz/CdzSolveViewModel.kt`: loads the selected challenge, starts/continues the attempt, parses tasks, holds drafts, and obtains the result after finishing.
- `data/ai/AiEndpoint.kt` and `AiEndpointStore`: store the selected OpenAI-compatible model endpoint.
- `data/repository/AiRepository.kt`: sends task text to the configured AI provider.
- `feature/cdz/CdzAiScriptRunner.kt`: builds the task prompt and parses the model's JSON answers.
- `feature/cdz/CdzNativeScreen.kt`: UI entry point for AI solving and explicit answer application.

## Runtime workflow

1. Use the active CDZ challenge already loaded by `CdzSolveViewModel`.
2. Collect the current tasks and image references with the existing CDZ helpers.
3. Build the script prompt with `buildCdzPromptText(..., mode = CdzPromptMode.SCRIPT, ...)`.
4. Send only task content to `AiRepository.complete()`. Never send Mosreg cookies, bearer tokens, or other session credentials to the model.
5. Put the model response in the assistant sheet as an editable draft.
6. Let the user inspect the draft and explicitly press **Применить** before calling `applyAndSaveAiScriptAnswers()`.
7. Do not call `finishAttempt()` automatically.
8. Show points only from the official result returned by the server after the user finishes the attempt. Do not fabricate a model-estimated official grade.

## Security rules

- Never embed a Mosreg JWT, cookie, refresh token, or model API key in source code, Git, logs, analytics, or prompts.
- Never accept a credential pasted into a skill prompt as a substitute for the app's normal login flow.
- Keep the AI provider API key in the app's existing encrypted endpoint settings.
- Do not log request headers, cookies, Authorization values, or raw credential-bearing responses.
- Handle expired sessions through the app's existing re-authentication flow.
- Do not bypass account restrictions, CAPTCHA, MFA, or server-side access controls.

## Required behavior change

The current upstream implementation called `applyAndSaveAiScriptAnswers(answer)` immediately after the model generated a response. That is not acceptable for draft-first behavior.

Use the accompanying patch:

`patches/0001-review-ai-answers-before-saving.patch`

After applying it, solving produces a draft and opens the assistant sheet. Saving remains a separate explicit user action.

## Validation

- Confirm AI generation opens the assistant sheet without changing server answers.
- Confirm the explicit **Применить** action is the only AI path that saves answers.
- Confirm normal manual save still works.
- Confirm the result screen uses the server's returned `score` and `max`.
- Confirm no secrets appear in logs, prompts, or repository files.
