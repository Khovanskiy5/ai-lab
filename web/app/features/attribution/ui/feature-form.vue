<script setup lang="ts">
import TermHint from "../../tutorial/ui/term-hint.vue";
import { modes } from "../model/attribution";
import type { Experiment } from "../model/experiment";
import TrialFields from "./trial-fields.vue";

const form = defineModel<Experiment>({ required: true });
defineProps<{
    /** Можно отправить запрос. */ available: boolean;
    /** Расчёт устарел. */ dirty: boolean;
}>();
const emit = defineEmits<{ calculate: [] }>();
const actions = {
    atlas: "Построить атлас и проверить",
    gradient: "Вычислить вклад",
    sae: "Обучить и проверить",
    neuron: "Проверить нейрон",
};
function calculate(): void {
    emit("calculate");
}
</script>

<template>
    <section>
        <nav class="row" aria-label="Исследование признаков Qwen">
            <button
                v-for="(name, key) in modes"
                :key="key"
                type="button"
                :aria-pressed="form.mode === key"
                @click="() => (form.mode = key)"
            >
                {{ name }}
            </button>
        </nav>
        <p v-if="form.mode === 'neuron'">
            На какие фрагменты текста сильнее всего реагирует один нейрон? Изменим его отклик и
            проверим, как это повлияет на продолжение другой фразы. <TermHint name="neuron" />
        </p>
        <p v-else-if="form.mode === 'gradient'">
            Какие части фразы влияют на оценку продолжения? Пройдём от оценки назад к входным
            числам. Градиент показывает чувствительность к малым изменениям, а не эффект удаления
            слова. <TermHint name="gradient" />
        </p>
        <p v-else-if="form.mode === 'atlas'">
            Один нейрон может участвовать в нескольких признаках, а один признак — опираться на
            многие нейроны. Сравним их отклики с признаками разреженного автоэнкодера (SAE) на
            выбранном слое. Ищите общий смысл по контекстам и проверяйте догадку на новых фразах.
            Сходство само по себе не доказывает общий смысл. <TermHint name="sae" />
        </p>
        <p v-else>
            Найдём повторяющиеся сочетания откликов нейронов. Для этого обучим небольшую сеть —
            автоэнкодер. Изменим один найденный признак и сравним прогнозы. Веса Qwen останутся
            прежними. <TermHint name="sae" />
        </p>
        <form @submit.prevent="calculate">
            <div class="row">
                <label class="grow"
                    >Фраза для прогноза
                    <input v-model="form.prompt" type="text" required maxlength="400" />
                </label>
                <label class="grow"
                    >Продолжение для проверки
                    <input
                        v-model="form.target"
                        type="text"
                        placeholder="Пусто — исходный лидер"
                        maxlength="60"
                    />
                </label>
            </div>
            <p>
                Фраза — до {{ form.mode === "gradient" ? 24 : 32 }} токенов. У продолжения важен
                начальный пробел. Из нескольких токенов проверяем только первый.
            </p>
            <div v-if="form.mode === 'gradient'" class="row">
                <label
                    >Шагов интегрирования
                    <input v-model.number="form.steps" type="number" min="0" max="16" required />
                </label>
                <label
                    >Начало пути
                    <select v-model="form.baseline">
                        <option value="space">Пробел на каждой позиции</option>
                        <option value="zero">Нулевые векторы</option>
                    </select>
                </label>
                <small>0 — только градиент и его произведение на вход. До 16 шагов.</small>
            </div>
            <TrialFields v-else v-model="form" />
            <div class="row submit">
                <button type="submit" class="primary" :aria-disabled="!available">
                    {{ actions[form.mode] }}
                </button>
                <small v-if="dirty">Поля изменены. Ниже — предыдущий расчёт.</small>
            </div>
        </form>
    </section>
</template>

<style scoped src="../styles/fields.css"></style>

<style scoped>
.grow {
    flex: 1 1 19rem;
}
input[type="text"] {
    flex: 1 1 12rem;
    min-width: 0;
    padding: 8px;
    font: inherit;
    background: var(--color-bg);
    color: var(--color-ink);
    border: 1px solid var(--color-edge);
    border-radius: 8px;
}
.submit {
    margin-top: 14px;
}
</style>
