<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";

import { percent } from "../../../contracts/trace";
import { number, type Pair, type Patch, type Path } from "../model/results";
import AttentionMap from "./attention-map.vue";
import TransferTest from "./transfer-test.vue";

const {
    data,
    active: isActive,
    ready: isReady,
} = defineProps<{
    /** Два синхронных прохода в одной модели. */
    data: Pair;
    /** Вкладка открыта. */
    active: boolean;
    /** Модель может выполнить перенос. */
    ready: boolean;
}>();
const emit = defineEmits<{ transfer: [patch: Patch] }>();
const step = ref(1);
const head = ref(1);
const threshold = ref(0);
const last = computed(() => data.distances.length - 1);
const layer = computed(() => Math.ceil(step.value / 2));
const differences = computed(() => data.heads[layer.value - 1] ?? []);
const maximum = computed(() => data.distances.indexOf(Math.max(...data.distances)));
const traces = computed(() => [data.left, data.right]);
const playing = ref(false);
const interval = 850;
let timer: ReturnType<typeof setInterval> | undefined;
function stop(): void {
    clearInterval(timer);
    playing.value = false;
}
function seek(index: number): void {
    stop();
    step.value = index;
}
function previous(): void {
    seek(step.value - 1);
}
function next(): void {
    seek(step.value + 1);
}
function peak(): void {
    seek(maximum.value);
}
function play(): void {
    if (playing.value) {
        stop();
        return;
    }
    if (step.value === last.value) {
        step.value = 0;
    }
    playing.value = true;
    timer = setInterval(() => {
        step.value++;
        if (step.value === last.value) {
            stop();
        }
    }, interval);
}
function stage(index: number): string {
    if (!index) {
        return "Эмбеддинги";
    }
    return `Слой ${String(Math.ceil(index / 2))} · ${index % 2 ? "после внимания" : "выход"}`;
}
function leader(path: Path): string {
    return `${path.leaders[step.value] ?? "—"} · ${percent(path.probabilities[step.value] ?? 0)}`;
}
function transfer(patch: Patch): void {
    stop();
    emit("transfer", patch);
}
watch(() => isActive, stop);
watch(
    () => data,
    () => {
        stop();
        if (!data.transfer) {
            step.value = 1;
            head.value = 1;
        }
    },
);
onBeforeUnmount(stop);
</script>
<template>
    <section>
        <div class="row between">
            <h2>{{ stage(step) }}</h2>
            <button type="button" @click="peak">
                Максимальное расхождение · {{ stage(maximum) }}
            </button>
        </div>
        <p>
            Сравниваем векторы последних позиций. Расстояние между ними:
            <b>{{ number(data.distances[step] ?? 0) }}</b
            >. Лидеры на промежуточных шагах — чтение через выходную матрицу, не окончательный
            ответ.
        </p>
        <div class="row options">
            <button type="button" :disabled="step === 0" @click="previous">← Назад</button>
            <button type="button" :disabled="step === last" @click="next">Вперёд →</button>
            <button type="button" @click="play">
                {{ playing ? "Приостановить" : "Проиграть запись" }}
            </button>
            <input
                v-model.number="step"
                type="range"
                min="0"
                :max="last"
                aria-label="Шаг двух проходов"
                @input="stop"
            />
        </div>
        <div class="pairing">
            <div v-for="(trace, i) in traces" :key="i" class="compare">
                {{ i ? "Б" : "А" }} · {{ i ? data.b : data.a }}
                <h3>{{ leader(trace) }}</h3>
            </div>
        </div>
        <template v-if="layer">
            <h3>Все позиции · слой {{ layer }}, голова {{ head }}</h3>
            <p>
                В строке — кто смотрит, в столбце — на кого. Сумма строки до фильтра — 100 %.
                Прочерк — будущая позиция, точка — вес ниже порога. Нажмите на ячейку, чтобы увидеть
                пару.
            </p>
            <div class="row">
                <label
                    >Голова
                    <select v-model="head">
                        <option v-for="i in differences.length" :key="i" :value="i">{{ i }}</option>
                    </select></label
                >
                <label
                    >Порог {{ threshold }} %
                    <input v-model.number="threshold" type="range" min="0" max="100"
                /></label>
            </div>
            <div class="pairing">
                <AttentionMap
                    v-for="(trace, i) in traces"
                    :key="i"
                    :data="trace"
                    :layer="layer"
                    :head="head"
                    :threshold="threshold"
                />
            </div>
            <TransferTest
                v-model="head"
                :layer="layer"
                :data="data"
                :ready="isReady"
                :step="step"
                @transfer="transfer"
            />
        </template>
    </section>
</template>
<style scoped>
.pairing {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1rem;
    margin-block-end: 1rem;
}
.options input {
    flex: 1;
}
@media (width <= 52rem) {
    .pairing {
        grid-template-columns: minmax(0, 1fr);
    }
}
</style>
