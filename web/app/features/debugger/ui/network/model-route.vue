<script setup lang="ts">
import { computed, ref } from "vue";

import { percent } from "../../../../contracts/trace";
import { resolve } from "../../../../contracts/workspace";
import TermHint from "../../../tutorial/ui/term-hint.vue";
import { leader, route } from "../../model/network";
import { viewer } from "../../model/viewer";
import RouteTable from "./route-table.vue";

const emit = defineEmits<{ expand: [index: number]; token: [position: number] }>();
const {
    current,
    selected_layer: layer,
    layer_count: count,
    width,
    vocab,
    frame,
    selected_pass: offset,
    run,
    inspect,
    mode,
    busy,
    isDemo,
} = viewer();
function investigate(): void {
    mode.value = resolve("circuits");
}
const tracked = ref(false);
const rows = computed(() => route(current.value, count.value, tracked.value ? "target" : "leader"));
const exit = computed(() => current.value?.layers[count.value - 1]?.end);
const next = computed(() => run.value?.passes[offset.value + 1]);
function advance(): void {
    inspect(offset.value + 1, 1);
}
function toggle(): void {
    tracked.value = !tracked.value;
}
</script>
<template>
    <section>
        <div class="row between">
            <h2>Фрагмент № {{ offset + 1 }} <TermHint name="token" /></h2>
            <button
                v-if="current?.target !== undefined"
                type="button"
                :aria-pressed="tracked"
                @click="toggle"
            >
                Следить за «{{ current.target }}»
            </button>
        </div>
        <template v-if="current">
            <p>Выберите входной токен, чтобы увидеть его связи с головами слоя {{ layer }}.</p>
            <div class="row tokens">
                <button
                    v-for="(token, i) in current.tokens"
                    :key="i"
                    type="button"
                    :disabled="!frame?.attention"
                    :title="`ID ${current.token_ids[i]}`"
                    @click="() => emit('token', i)"
                >
                    {{ i + 1 }} · {{ token }}
                </button>
            </div>
        </template>
        <p v-else>Нажмите F10 для первого шага или «Запустить» для всего прохода.</p>
        <div class="terminal">
            <div class="caption"><b>Как модель читает фразу</b><TermHint name="vector" /></div>
            <div>Каждый фрагмент текста превращается в список из {{ width }} чисел.</div>
            <div v-if="current">Первый лидер: {{ leader(current.input) }}</div>
        </div>
        <p v-if="tracked && current?.target !== undefined">
            На узлах — место и вероятность «{{ current.target }}» при чтении после каждого слоя.
        </p>
        <p v-else>
            В узле — лидер и его вероятность, если прочитать последнюю позицию здесь. Это ещё не
            итоговый выбор.
        </p>
        <div class="chain">
            <div v-for="(row, i) in rows" :key="i" class="strand">
                <button
                    v-for="node in row"
                    :key="node.index"
                    type="button"
                    :aria-pressed="layer === node.index"
                    :disabled="!current?.layers[node.index - 1]"
                    :title="`Слой ${node.index} · ${node.stage} · ${node.label} ${node.score}`"
                    @click="() => emit('expand', node.index)"
                >
                    <b>Слой {{ node.index }}</b>
                    <span>{{ node.label }}</span>
                    <span>{{ node.score || node.stage }}</span>
                    <small v-if="node.score && node.stage !== 'Выход'">{{ node.stage }}</small>
                </button>
            </div>
        </div>
        <div class="terminal">
            <div class="caption"><b>Выбор продолжения</b><TermHint name="score" /></div>
            <div>
                Модель оценивает {{ vocab.toLocaleString("ru-RU") }} вариантов и выбирает самый
                вероятный.
            </div>
            <template v-if="current?.target !== undefined && exit">
                <div class="row candidates">
                    <span v-for="([token, score], i) in exit.top" :key="i"
                        >{{ token }} · {{ percent(score) }}</span
                    >
                </div>
                <div class="row">
                    <h3>
                        Выбран фрагмент <code>{{ current.target }}</code>
                    </h3>
                    <button
                        v-if="!offset && !isDemo"
                        type="button"
                        :disabled="busy"
                        @click="investigate"
                    >
                        Исследовать исходную фразу →
                    </button>
                    <button v-if="next" type="button" @click="advance">
                        С этим токеном → проход {{ offset + 2 }}
                    </button>
                </div>
            </template>
            <p v-else>Результат появится после последнего слоя.</p>
        </div>
        <RouteTable v-if="current" :pass="current" />
    </section>
</template>
<style scoped>
.tokens {
    max-block-size: 9rem;
    overflow: auto;
}
.terminal {
    margin-block-start: 0.75rem;
    padding: 0.75rem;
    border-radius: 0.625rem;
    background: var(--color-wash);
    font-size: 0.875rem;
}
.caption {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-block-end: 0.25rem;
    font-size: 1rem;
}
.candidates {
    margin-block: 0.5rem;
}
.chain {
    --gap: 1.25rem;
    margin-block: var(--gap);
}
.strand {
    display: flex;
    gap: var(--gap);
    margin-block-start: var(--gap);
}
.strand:nth-child(even) {
    flex-direction: row-reverse;
}
.strand button {
    position: relative;
    flex: 0 0 calc((100% - 3 * var(--gap)) / 4);
    min-inline-size: 0;
    padding: 0.375rem 0.125rem;
}
.strand span {
    display: block;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.strand button::after,
.strand:first-child button:first-child::before {
    position: absolute;
    color: var(--color-action);
    font-size: 1rem;
    line-height: var(--gap);
    inline-size: var(--gap);
    content: "→";
    inset-inline-start: 100%;
    inset-block-start: calc(50% - var(--gap) / 2);
}
.strand:nth-child(even) button:not(:last-child)::after {
    content: "←";
    inset-inline-start: calc(-1 * var(--gap));
}
.strand button:last-child::after,
.strand:first-child button:first-child::before {
    content: "↓";
    inset-inline-start: calc(50% - var(--gap) / 2);
    inset-block-start: 100%;
}
.strand:first-child button:first-child::before {
    inset-block-start: calc(-1 * var(--gap));
}
@media (width <= 36rem) {
    .chain {
        --gap: 0.875rem;
    }
    .strand button,
    .strand small {
        font-size: 0.75rem;
    }
}
</style>
