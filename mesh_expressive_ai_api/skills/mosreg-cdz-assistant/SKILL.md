---
name: mosreg-cdz-assistant
description: Получает доступные пользователю задания ЦДЗ из официального Mosreg API, передаёт содержание подключённой модели ИИ на решение и показывает ответы с проверкой и оценкой. Не отправляет ответы без подтверждения.
---

# Mosreg ЦДЗ Assistant — skill specification

## Назначение
Android-интеграция для mesh_expressive. Авторизованный пользователь просматривает доступные ЦДЗ, выбирает задание, получает решение от настроенной OpenAI-compatible модели и видит разбор, ответы и предварительную оценку.

## Статус
Это спецификация интеграции, а не готовый APK и не подтверждённая реализация Mosreg API. В репозитории mesh_expressive уже есть клиент OpenAI-compatible API и UI настроек ИИ. Для Mosreg adapter нужны официальные endpoint-ы/схемы ответов: переданный ранее JWT содержит scope `openid profile`, поэтому по нему нельзя подтвердить право чтения ЦДЗ.

## Безопасность
- Не хранить JWT или API-ключи в исходниках, Git, логах, аналитике или промптах.
- Получать токен только через штатную авторизацию Mosreg и хранить его в Android Keystore-backed encrypted storage.
- Не принимать токен через чат, URL query string или clipboard.
- Учитывать срок действия токена; при 401/403 просить повторную авторизацию.
- Не обходить CAPTCHA, MFA, ограничения доступа или серверные проверки.
- Не отправлять ответы в Mosreg автоматически. Только чтение заданий и подготовка черновика; отправка — отдельное явное действие пользователя.

## Поток работы
1. Пользователь входит через официальный поддерживаемый Mosreg flow.
2. MosregRepository получает список доступных ЦДЗ.
3. Пользователь выбирает задание.
4. Parser нормализует текст, варианты ответов, изображения и критерии.
5. AiRepository отправляет задание в выбранную модель.
6. Ответ валидируется по JSON-схеме и показывается в UI.
7. UI показывает решение, объяснение и предварительную оценку. Оценка помечается как предварительная, если официальные критерии/проверка недоступны.
8. Пользователь самостоятельно решает, что делать дальше. Автоотправки нет.

## Предлагаемые интерфейсы Kotlin

```kotlin
interface MosregRepository {
    suspend fun listAvailableAssignments(): Result<List<CdzAssignment>>
    suspend fun getAssignment(id: String): Result<CdzAssignment>
}

data class CdzAssignment(
    val id: String,
    val title: String,
    val subject: String?,
    val dueAt: String?,
    val tasks: List<CdzTask>
)

data class CdzTask(
    val id: String,
    val prompt: String,
    val options: List<String> = emptyList(),
    val imageUrls: List<String> = emptyList(),
    val maxScore: Double? = null
)

data class AiCdzSolution(
    val answers: List<AiTaskAnswer>,
    val explanation: String,
    val estimatedScore: Double?,
    val maxScore: Double?,
    val confidence: Double?
)

data class AiTaskAnswer(
    val taskId: String,
    val answer: String,
    val explanation: String
)
```

## Требования к реализации
- Mosreg HTTP API endpoints и DTO должны быть основаны на официальной документации или фактически наблюдаемом штатном клиентском трафике пользователя; не угадывать URL и payload.
- Отдельный MosregApiService, MosregRepository и MosregAuthStore.
- Использовать HTTPS, таймауты, обработку 401/403/429 и сетевых ошибок.
- Не передавать токен Mosreg в AiRepository. ИИ получает только содержание выбранного задания.
- Проверять JSON ответа модели; при невалидном JSON показывать ошибку, не применять ответы.
- Исправить текущий риск mesh_expressive: solveWithAi не должен вызывать applyAndSaveAiScriptAnswers автоматически. Генерация и сохранение должны быть разными действиями.
- Не заявлять, что оценка официальная, если она рассчитана моделью.

## Критерии готовности
- Пользователь может авторизоваться официальным способом.
- Список и карточка ЦДЗ загружаются из подтверждённых endpoint-ов.
- Решение отображается без автоматического сохранения/отправки.
- API-ключ ИИ и токен Mosreg не попадают в логи или репозиторий.
- Есть тесты DTO, ошибок авторизации и JSON-валидации.
