<script setup lang="ts">
import { type Draft, phrases, preset, type Tab, triples } from "../model/requests";

const draft = defineModel<Draft>({ required: true });
const { tab } = defineProps<{
    /** Выбранная операция. */
    tab: Tab;
    /** Доступное число слоёв. */
    count: number;
    /** Разрешён немедленный расчёт. */
    ready: boolean;
}>();
const emit = defineEmits<{ calculate: []; schedule: [] }>();
const actions = { path: "Построить путь", steer: "Проверить сдвиг", math: "Вычислить сумму" };
function calculate(): void {
    emit("calculate");
}
function schedule(): void {
    emit("schedule");
}
function change(value: number): void {
    draft.value.strength = value;
    schedule();
}
function apply(index: number): void {
    draft.value = preset(draft.value, tab, index);
    calculate();
}
</script>

<template>
    <form @submit.prevent="calculate">
        <div v-if="tab === 'math'" class="row">
            <label v-for="(name, i) in ['A', '− B', '+ C']" :key="i"
                >{{ name }} <input v-model="draft.terms[i]" required maxlength="60"
            /></label>
        </div>
        <div v-else class="row">
            <label class="grow"
                >Начало фразы <input v-model="draft.prompt" required maxlength="400"
            /></label>
            <label v-if="tab === 'path'" class="grow"
                >До 4 кандидатов через запятую
                <input v-model="draft.words" required maxlength="240"
            /></label>
            <template v-else
                ><label>Направление <input v-model="draft.target" required maxlength="60" /></label
                ><label
                    >После слоя
                    <select v-model="draft.layer" @change="schedule">
                        <option v-for="i in count" :key="i" :value="i">{{ i }}</option>
                    </select></label
                ></template
            >
        </div>
        <div v-if="tab === 'steer'" class="row strength">
            <label class="grow"
                >Сдвиг: {{ draft.strength }} %
                <input
                    v-model.number="draft.strength"
                    type="range"
                    min="-50"
                    max="50"
                    @input="schedule"
            /></label>
            <button
                v-for="n in [-5, -1, 0, 1, 5]"
                :key="n"
                type="button"
                :aria-pressed="draft.strength === n"
                @click="() => change(n)"
            >
                {{ n > 0 ? "+" : "" }}{{ n }} %
            </button>
        </div>
        <div class="row actions">
            <button type="submit" class="primary" :aria-disabled="!ready">
                {{ actions[tab] }}
            </button>
            <label
                ><input v-model="draft.spaces" type="checkbox" /> Добавить пробел перед
                {{ tab === "math" ? "словами" : "кандидатами" }}</label
            >
            <button
                v-for="(p, i) in tab === 'math' ? triples : phrases"
                :key="i"
                type="button"
                class="link"
                :disabled="!ready"
                @click="() => apply(i)"
            >
                {{ tab === "math" ? p.join(" · ") : p[0] }}
            </button>
        </div>
    </form>
</template>

<style scoped>
.grow {
    flex: 1;
    min-inline-size: min(100%, 15rem);
}

form label {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}

input:not([type]),
input[type="range"] {
    flex: 1;
    min-inline-size: 6.875rem;
    max-inline-size: 100%;
}

input:not([type]) {
    color: var(--color-ink);
    background: var(--color-bg);
    border: 1px solid var(--color-edge);
    border-radius: 0.5rem;
    padding: 0.5rem;
    font: inherit;
}

.actions,
.strength {
    margin-block-start: 0.75rem;
}
</style>
