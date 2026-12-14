<script setup lang="ts">
import TermHint from "../../tutorial/ui/term-hint.vue";
import { type defaults, fields, type Result } from "../model/generation";

const settings = defineModel<typeof defaults>("settings", { required: true });
const options = defineModel<{ seed: number; steps: number; beam: number }>("options", {
    required: true,
});
defineProps<{
    /** Выполняется расчёт или модель недоступна. */ blocked: boolean;
    /** Параметры изменились после расчёта. */ stale: boolean;
}>();
const emit = defineEmits<{ generate: [operation: Result["operation"]] }>();
const hints = {
    temperature: "random",
    top_k: "filters",
    top_p: "filters",
    min_p: "filters",
    repetition: "repeat",
} as const;
function generate(event: SubmitEvent): void {
    const operation = event.submitter?.getAttribute("value");
    emit("generate", operation === "beam" || operation === "sample" ? operation : "inspect");
}
</script>

<template>
    <form @submit.prevent="generate">
        <fieldset class="row" :disabled="blocked">
            <legend>Как выбирать продолжение</legend>
            <div v-for="[key, title, min, max, step] in fields" :key="key" class="row">
                <label
                    >{{ title }}
                    <input
                        v-model.number="settings[key]"
                        type="number"
                        :min="min"
                        :max="max"
                        :step="step"
                        required
                    /> </label
                ><TermHint :name="hints[key]" />
            </div>
            <label
                >Зерно (seed)<input
                    v-model.number="options.seed"
                    type="number"
                    min="0"
                    max="2147483647"
                    required
            /></label>
            <TermHint name="seed" />
            <label
                >Шагов<input v-model.number="options.steps" type="number" min="1" max="8" required
            /></label>
            <label
                >Лучей<input v-model.number="options.beam" type="number" min="1" max="3" required
            /></label>
        </fieldset>
        <p>
            При температуре 0 модель всегда берёт самый вероятный вариант. Увеличьте температуру,
            чтобы дать шанс другим. Top-K, Top-P и Min-P ограничивают набор вариантов. Штраф выше 1
            уменьшает вероятность повторов.
        </p>
        <div class="row">
            <button type="submit" :aria-disabled="blocked">Пересчитать вероятности</button>
            <button type="submit" value="sample" class="primary" :aria-disabled="blocked">
                Выбрать случайно
            </button>
            <button type="submit" value="beam" :aria-disabled="blocked">Сравнить цепочки</button>
            <TermHint name="beam" />
        </div>
        <p v-if="stale">Настройки изменены. Пересчитайте вероятности или запустите генерацию.</p>
    </form>
</template>

<style scoped>
fieldset {
    min-width: 0;
    margin: 16px 0 0;
    padding: 6px 0;
    border: 0;
}
legend {
    font-weight: 600;
}
input[type="number"] {
    display: block;
    width: 8em;
}
</style>
