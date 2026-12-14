<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { type Pass } from "../../../contracts/trace";
import ForecastLesson from "./forecast-lesson.vue";
import LayerLesson from "./layer-lesson.vue";
import LessonPipeline from "./lesson-pipeline.vue";
import PredictionTrial from "./prediction-trial.vue";
import TokenLesson from "./token-lesson.vue";

interface Dimensions {
    width: number;
    count: number;
    vocab: number;
    heads: number;
}
const { pass, model } = defineProps<{
    /** Доступные результаты одного прохода. */
    pass: Pass | undefined;
    /** Размеры модели для пояснений. */
    model: Dimensions;
    /** Номер прохода, начиная с нуля. */
    index: number;
    /** Можно запустить готовый пример. */
    ready: boolean;
    /** Вычисление ещё не завершено. */
    busy: boolean;
}>();
const emit = defineEmits<{
    example: [];
    open: [layer: number];
    test: [trial: { layer: number; guess: string }];
}>();
const step = ref(0);
const guess = ref("");
const prediction = ref("");
const titles = ["Текст", "Числа", "Внимание", "Поправка", "Прогноз", "Проверка"];
const choice = ref<number>();
const chosen = computed({
    get: () => choice.value ?? Math.max(1, model.count - 1),
    set: (value: number) => {
        choice.value = value;
    },
});
const target = computed(() => pass?.target);
watch(
    () => pass,
    () => {
        prediction.value = "";
    },
);
function go(n: number): void {
    step.value = n;
}
function inspect(layer: number): void {
    emit("open", layer);
}
function example(): void {
    emit("example");
}
function back(): void {
    go(step.value - 1);
}
function advance(): void {
    go((step.value + 1) % titles.length);
}
function test(trial: { layer: number; guess: string }): void {
    emit("test", trial);
}
</script>
<template>
    <div class="row between">
        <h2>Как модель выбирает продолжение</h2>
        <button v-if="!pass" type="button" :disabled="!ready" class="primary" @click="example">
            Предсказать один фрагмент
        </button>
    </div>
    <p v-if="!pass">
        Что появится следующим в поле выше? Запишите свою догадку и нажмите «Предсказать один
        фрагмент». Откройте «Прогноз», чтобы сравнить свой вариант с выбором модели.
    </p>
    <div v-if="!pass" class="row">
        <label
            >Ваш вариант (необязательно)
            <input v-model="guess" placeholder="Что будет дальше?" maxlength="50"
        /></label>
    </div>
    <nav aria-label="Этапы вычисления">
        <button
            v-for="(name, i) in titles"
            :key="i"
            type="button"
            :aria-pressed="step === i"
            @click="() => go(i)"
        >
            <small>0{{ i + 1 }}</small
            >{{ name }}
        </button>
    </nav>
    <LessonPipeline
        v-if="pass"
        :size="pass.tokens.length"
        :width="model.width"
        :count="model.count"
        :chosen="chosen"
        :target="target"
        @go="go"
    />
    <div class="lesson">
        <TokenLesson
            v-if="step < 2"
            :step="step"
            :pass="pass"
            :width="model.width"
            :count="model.count"
            @open="inspect"
        />
        <LayerLesson
            v-else-if="step < 4"
            :step="step"
            :pass="pass"
            :chosen="chosen"
            :heads="model.heads"
            @open="inspect"
        />
        <ForecastLesson
            v-else-if="step === 4"
            :pass="pass"
            :vocab="model.vocab"
            :guess="guess"
            :index="index"
        />
        <PredictionTrial
            v-else
            v-model="prediction"
            :chosen="chosen"
            :target="target"
            :busy="busy"
            @test="test"
        />
    </div>
    <div class="row between">
        <button type="button" :disabled="step === 0" @click="back">← Назад</button>
        <label v-if="[2, 3, 5].includes(step)"
            >Слой
            <select v-model="chosen">
                <option v-for="n in model.count" :key="n" :value="n">{{ n }}</option>
            </select></label
        >
        <span v-else>Шаг {{ step + 1 }} из {{ titles.length }}</span>
        <button type="button" @click="advance">
            {{ step === 5 ? "К началу" : "Дальше →" }}
        </button>
    </div>
</template>
<style scoped>
nav {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 8px;
    margin: 16px 0;
}
nav button {
    display: grid;
    text-align: left;
    gap: 4px;
    font-weight: 650;
}
nav small {
    font-size: 12px;
    font-weight: 400;
}
.lesson {
    border-left: 3px solid var(--color-bar);
    padding: 4px 16px;
    margin: 16px 0;
}
input {
    font: inherit;
    padding: 6px;
    border-radius: 6px;
    border: 1px solid var(--color-edge);
}
@media (max-width: 750px) {
    nav {
        grid-template-columns: repeat(3, 1fr);
    }
}
</style>
