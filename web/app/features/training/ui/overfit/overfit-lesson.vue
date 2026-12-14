<script setup lang="ts">
import { computed, ref, shallowRef, watch } from "vue";

import type { LabRequest, LabSignal } from "../../../../contracts/lab";
import { percent } from "../../../../contracts/trace";
import example from "../../../../data/overfit.json";
import { loss, visible } from "../../model/numbers";
import { minimum as optimum, type Run, series } from "../../model/overfit";
import { entry } from "../../model/plot";
import OverfitControls from "./overfit-controls.vue";
import OverfitGraph from "./overfit-graph.vue";
import OverfitHistory from "./overfit-history.vue";

const { signal, ...status } = defineProps<{
    /** Ответ лаборатории на последний запрос. */
    signal: LabSignal | undefined;
    /** Поддерживается обучение на своих фразах. */
    live: boolean;
    /** Доступно соединение с моделью. */
    ready: boolean;
    /** Выполняется расчёт. */
    pending: boolean;
}>();
const emit = defineEmits<{ request: [request: LabRequest] }>();
const run = shallowRef<Run>(example);
const history = computed(() => run.value.history);
const last = computed(() => history.value.length - 1);
const best = computed(() => optimum(history.value));
const step = ref(optimum(example.history));
const hover = ref<number>();
const index = computed(() => hover.value ?? step.value);
const current = computed(() => entry(history.value, index.value));
const minimum = computed(() => entry(history.value, best.value));
const end = computed(() => entry(history.value, last.value));
const same = computed(() => run.value.train === run.value.validation);
const diverged = computed(
    () => end.value.train < minimum.value.train && end.value.validation > minimum.value.validation,
);
function show(result: Run): void {
    run.value = result;
    hover.value = undefined;
    step.value = best.value;
}

function reset(): void {
    show(example);
}
function request(options: LabRequest): void {
    emit("request", options);
}
watch(
    () => signal,
    (message) => {
        if (message?.kind === "overfit") {
            show(message.data);
        }
    },
);
</script>

<template>
    <div class="lesson">
        <h3>Когда лучше остановить обучение?</h3>
        <p>
            Символьный трансформер учится угадывать следующий знак. Веса меняются только по учебному
            тексту. После каждого шага измеряем ошибку на обоих текстах. <b>Чем ниже, тем лучше.</b>
        </p>
        <div class="pair">
            <div v-for="s in series" :key="s.key">
                <b class="swatch" :class="s.key">{{ s.title }}</b>
                <div class="phrase">{{ run[s.key] }}</div>
            </div>
        </div>
        <div class="layout">
            <OverfitGraph
                v-model:step="step"
                v-model:hover="hover"
                :history="history"
                :best="best"
            />
            <div class="readout">
                <b>Шаг {{ index }} из {{ last }}</b>
                <div v-for="s in series" :key="s.key" class="row between">
                    <span class="swatch" :class="s.key">{{ s.title }}</span>
                    <b>{{ loss(current[s.key]) }}</b>
                </div>
                <hr />
                В проверочном тексте после «{{ run.prefix }}» нужен знак
                <b>«{{ visible(run.expected) }}»</b>.
                <div class="phrase">
                    {{ run.prefix }}<mark>{{ visible(current.prediction) }}</mark>
                </div>
                <b>{{ current.prediction === run.expected ? "Верно" : "Ошибка" }}</b
                >. Уверенность в выборе {{ percent(current.confidence) }}.
                <div>Шанс правильного знака: {{ percent(current.correct) }}.</div>
            </div>
        </div>
        <p v-if="same">
            <b>Это проверка наизусть.</b> Обе линии совпадают: по знакомому тексту нельзя судить о
            работе на новом.
        </p>
        <p v-else-if="diverged">
            <b>Признак переобучения.</b> С шага {{ best }} до шага {{ last }} ошибка на учебном
            тексте снизилась с {{ loss(minimum.train) }} до {{ loss(end.train) }}, а на проверочном
            выросла с {{ loss(minimum.validation) }} до {{ loss(end.validation) }}. Для этой
            проверки лучше было сохранить веса на шаге {{ best }}. Это называется ранней остановкой.
        </p>
        <p v-else>
            В конце этого прогона нет явного расхождения с минимумом проверки. Переобучение не
            обязано появиться за 50 шагов.
        </p>
        <p class="note">
            {{
                run === example
                    ? "Запись реального обучения в PyTorch."
                    : "Результат локального обучения в PyTorch."
            }}
            Ползунок показывает запись, не меняя веса. Минимум выбран по всему проверочному тексту,
            а не по одной букве. Один короткий пример не оценивает качество на других текстах.
        </p>
        <OverfitControls
            :live="status.live"
            :ready="status.ready"
            :pending="status.pending"
            @request="request"
            @restore="reset"
        />
        <OverfitHistory :run="run" />
    </div>
</template>

<style scoped>
.pair,
.layout {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    margin: 14px 0;
}
.layout {
    grid-template-columns: minmax(0, 1.8fr) minmax(290px, 1fr);
    align-items: center;
}
.phrase {
    white-space: pre-wrap;
    font-size: 1.2rem;
    margin: 5px 0;
}
.train::before {
    color: var(--color-bar);
}
.validation::before {
    color: var(--color-dropout);
}
.swatch::before {
    content: "";
    display: inline-block;
    width: 28px;
    border-top: 3px solid;
    margin-right: 8px;
    vertical-align: middle;
}
.swatch.validation::before {
    border-top-style: dashed;
}
.readout {
    padding: 16px;
    border: 1px solid var(--color-edge);
    border-radius: 10px;
    line-height: 1.8;
}
.readout .phrase {
    font-size: 1.5rem;
}
mark {
    background: var(--color-wash);
    color: var(--color-ink);
    border-bottom: 2px solid;
    font-weight: 700;
}
.note {
    font-size: 14px;
    color: var(--color-muted);
}
@media (max-width: 820px) {
    .layout {
        grid-template-columns: 1fr;
    }
}
@media (max-width: 500px) {
    .pair {
        grid-template-columns: 1fr;
        gap: 6px;
    }
}
</style>
