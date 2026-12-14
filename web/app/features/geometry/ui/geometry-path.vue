<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";

import { degrees, type Trajectory } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import type { Destination } from "../model/requests";
import { at, path, stage } from "../model/vectors";
import PathCandidates from "./path-candidates.vue";
import VectorScene from "./vector-scene.vue";

const { data, ...status } = defineProps<{
    /** Траектория последней позиции по слоям. */
    data: Trajectory;
    /** Вкладка пути видна. */
    active: boolean;
}>();
const emit = defineEmits<{ steer: [destination: Destination] }>();
const states = 3;
const interval = 480;
const selected = ref<number>();
const frame = computed({
    get: () => selected.value ?? Math.max(0, data.points.length - states),
    set: (value: number) => {
        selected.value = value;
    },
});
const detail = ref(false);
const playing = ref(false);
const last = computed(() => data.points.length - 1);
const layer = computed(() => Math.max(1, Math.ceil(frame.value / 2)));
const first = computed(() => 2 * (layer.value - 1));
const biggest = computed(() => data.rotations.indexOf(Math.max(...data.rotations)) + 1);
const captions = computed(() =>
    data.lengths.map((length, index) => {
        const turn = index ? ` · Поворот за шаг: ${degrees(at(data.turns, index - 1))}` : "";
        const leader = at(data.leaders, index);
        return `${stage(index)} · Лидер: ${leader} · Длина: ${decimal(length)}${turn}`;
    }),
);
const arrows = computed(() => {
    const points = detail.value
        ? at(data.local, layer.value - 1)
        : data.points.slice(first.value, first.value + states);
    return path(points, frame.value - first.value);
});
function steer(destination: Destination): void {
    emit("steer", destination);
}
let timer: ReturnType<typeof setInterval> | undefined;
function stop(): void {
    clearInterval(timer);
    playing.value = false;
}
function select(i: number): void {
    stop();
    frame.value = i;
}
function play(): void {
    if (playing.value) {
        stop();
        return;
    }
    detail.value = false;
    frame.value = 0;
    playing.value = true;
    timer = setInterval(() => {
        frame.value++;
        if (frame.value >= last.value) {
            stop();
        }
    }, interval);
}
watch(() => status.active, stop);
onBeforeUnmount(stop);
function overview(): void {
    detail.value = false;
}
function zoom(): void {
    detail.value = true;
}
function previous(): void {
    select(frame.value - 1);
}
function next(): void {
    select(frame.value + 1);
}
function jump(): void {
    select(2 * biggest.value);
}
</script>

<template>
    <div>
        <div class="row between">
            <h3>{{ stage(frame) }}</h3>
            <div class="row">
                <button type="button" :aria-pressed="!detail" @click="overview">Весь путь</button
                ><button type="button" :aria-pressed="detail" @click="zoom">Слой крупно</button>
            </div>
        </div>
        <div class="grid">
            <VectorScene
                :arrows="arrows"
                :track="detail ? [] : data.points"
                :cursor="frame"
                :captions="captions"
                title="Вход и поправки слоя. Перетаскивайте мышью для поворота."
                @seek="select"
            />
            <div>
                <p>
                    Одна стрелка — {{ data.width }} чисел. Вход + поправка внимания + поправка MLP =
                    выход слоя. Поворот графика меняет только вид, а не значения векторов.
                </p>
                <div class="row">
                    <button type="button" @click="play">
                        {{ playing ? "Пауза" : "▶ Пройти все слои" }}</button
                    ><button type="button" :disabled="!frame" @click="previous">← Назад</button
                    ><button type="button" :disabled="frame === last" @click="next">Далее →</button>
                </div>
                <label class="stage"
                    >Перейти к этапу
                    <select v-model="frame" @change="stop">
                        <option v-for="n in last + 1" :key="n" :value="n - 1">
                            {{ stage(n - 1) }}
                        </option>
                    </select>
                </label>
                <input
                    v-model.number="frame"
                    aria-label="Этап вычисления"
                    type="range"
                    min="0"
                    :max="last"
                    @input="stop"
                />
                <div class="row between">
                    <span>Вход</span><span>{{ frame }} / {{ last }}</span
                    ><span>Выход</span>
                </div>
                <p>
                    Длина состояния: <b>{{ decimal(at(data.lengths, frame)) }}</b
                    >.<template v-if="frame">
                        На этом шаге добавили вектор длиной
                        <b>{{ decimal(at(data.changes, frame - 1)) }}</b
                        >. Поворот относительно прошлого шага:
                        <b>{{ degrees(at(data.turns, frame - 1)) }}</b
                        >.</template
                    >
                </p>
                <p>
                    За весь слой {{ layer }} направление меняется на
                    <b>{{ degrees(at(data.rotations, layer - 1)) }}</b
                    >. Повороты двух операций не обязательно складываются.
                </p>
                <button type="button" class="link" @click="jump">
                    Самый большой поворот: слой {{ biggest }} ·
                    {{ degrees(at(data.rotations, biggest - 1)) }}
                </button>
                <p v-if="detail">
                    Три состояния слоя помещаются в три измерения без потери длин и углов. При смене
                    слоя оси строятся заново. На плоском экране углы могут выглядеть иначе.
                </p>
                <p v-else>
                    Общие оси для всех слоёв. Проекция сохраняет {{ percent(data.fraction) }} суммы
                    квадратов длин, а не «процент смысла». Кружки — выходы слоёв, пунктир —
                    оставшийся путь записи. Числа рядом рассчитаны до проекции.
                </p>
            </div>
        </div>
        <PathCandidates :data="data" :frame="frame" :layer="layer" @steer="steer" @seek="select" />
    </div>
</template>

<style scoped>
.stage {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-block: 0.75rem;
}
input[type="range"] {
    inline-size: 100%;
    margin: 1rem 0 0;
}
</style>
