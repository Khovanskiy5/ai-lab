<script setup lang="ts">
import { ref, shallowRef, watch } from "vue";

import { decimal, type LabData, type LabRequest, type LabSignal } from "../../../contracts/lab";

const { signal } = defineProps<{
    /** Ответ сервера, в том числе сигнал сброса. */
    signal: LabSignal | undefined;
    /** Разрешено обучение. */
    ready: boolean;
    /** Ожидается ответ. */
    pending: boolean;
}>();
const emit = defineEmits<{ request: [request: LabRequest]; overfit: [] }>();
const corpus = ref("мама мыла раму. мама мыла раму. мама мыла раму.");
const training = shallowRef<LabData["train"]>();
const prior = shallowRef<LabData["train"]>();
watch(
    () => signal,
    (result) => {
        if (result === undefined) {
            training.value = undefined;
            prior.value = undefined;
        } else if (result.kind === "train") {
            training.value = result.data;
        }
    },
);
function request(steps = 0): void {
    prior.value = steps === 0 ? undefined : training.value;
    emit("request", { kind: "train", prompt: corpus.value, steps, reset: steps === 0 });
}
function text(value: string): string {
    return value.replaceAll(" ", "␣").replaceAll("\n", "↵");
}
function overfit(): void {
    emit("overfit");
}
function create(): void {
    request();
}
</script>

<template>
    <h3>Обучить маленький трансформер с нуля</h3>
    <button type="button" :disabled="pending" @click="overfit">
        Что будет, если учить слишком долго? →
    </button>
    <p>
        Один блок, две головы внимания. Вместо токенов Qwen здесь отдельные символы. Из каждой
        позиции модель учится угадывать следующий символ. Начальная инициализация воспроизводима.
        Веса Qwen не меняются.
    </p>
    <textarea v-model="corpus" aria-label="Учебный текст" maxlength="128" />
    <div class="row">
        <button type="button" class="primary" :disabled="!ready" @click="create">
            {{ training ? "Создать заново" : "Создать модель" }}</button
        ><button
            v-for="n in [1, 10, 50]"
            :key="n"
            type="button"
            :disabled="!ready || !training || training.text !== corpus"
            @click="() => request(n)"
        >
            +{{ n }} {{ n === 1 ? "шаг" : "шагов" }}
        </button>
    </div>
    <p v-if="training && training.text !== corpus">
        Текст изменён. Создайте модель заново, чтобы обучать её на новом тексте.
    </p>
    <template v-if="training">
        <p>
            Параметров: {{ training.parameters.toLocaleString("ru-RU") }} · шагов:
            {{ training.steps }}. Первые два символа подаются на вход, следующие 18 выбираются по
            максимальной вероятности.
        </p>
        <p v-if="prior">
            До шага: <code>{{ text(prior.generated) }}</code>
        </p>
        <div class="sentence">
            {{ text(training.generated.slice(0, 2))
            }}<mark>{{ text(training.generated.slice(2)) }}</mark>
        </div>
        <p>
            Средняя ошибка на этом тексте:
            <b
                >{{ decimal(training.history[0] ?? Number.NaN) }} →
                {{ decimal(training.history.at(-1) ?? Number.NaN) }}</b
            >. Вес [0, 0] выходной матрицы для «{{ text(training.symbol) }}»:
            <span v-if="prior">{{ decimal(prior.weight) }} → </span>{{ decimal(training.weight) }}.
        </p>
        <details>
            <summary>Как прошли шаги обучения?</summary>
            <p>
                На каждом шаге считаем среднее значение −ln вероятности правильного символа.
                Обратное распространение вычисляет градиенты, AdamW обновляет параметры. Маленькая
                ошибка на знакомой фразе не означает умение писать новые тексты.
            </p>
            <div class="row">
                <code v-for="(v, i) in training.history" :key="i"
                    >{{ training.steps - training.history.length + 1 + i }}: {{ decimal(v) }}</code
                >
            </div>
        </details>
    </template>
</template>
