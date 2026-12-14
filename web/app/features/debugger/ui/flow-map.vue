<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";

import type { Pass } from "../../../contracts/trace";
import TermHint from "../../tutorial/ui/term-hint.vue";

const { pass, layer, count } = defineProps<{
    /** Проход генерации для выбранного токена. */
    pass: Pass | undefined;
    /** Номер выбранного слоя, начиная с единицы. */
    layer: number;
    /** Количество слоёв модели. */
    count: number;
}>();
const emit = defineEmits<{ expand: [stage: string] }>();
const frame = computed(() => pass?.layers[layer - 1]);
const steps = [
    ["before", "Вход", "Вектор приходит из таблицы токенов или предыдущего слоя."],
    ["norm", "Масштаб", "RMSNorm выравнивает масштаб. Исходный вход сохраняется."],
    ["q", "Запрос", "Запрос (Q) сравнивают с ключами (K), чтобы узнать долю каждого значения (V)."],
    [
        "mixed",
        "Внимание",
        "Каждая голова смешивает данные фрагментов. Затем их результаты объединяются.",
    ],
    ["middle", "Сумма 1", "К исходному входу прибавляется результат внимания."],
    [
        "neurons",
        "Нейроны",
        "Небольшая сеть (MLP) вычисляет поправку для каждого фрагмента отдельно.",
    ],
    [
        "mlp_out",
        "Проекция",
        "Вес из раздела «Параметры и опыты» участвует в сжатии 4 864 чисел до 896.",
    ],
    [
        "end",
        "Сумма 2",
        "Добавляем поправку нейронов. Дальше — следующий слой или итоговый прогноз.",
    ],
] as const;
const interval = 1300;
const partial = steps.findIndex(([key]) => key === "middle") + 1;
const available = computed(() => {
    if (!frame.value) {
        return 0;
    }
    if (frame.value.bypass === true) {
        return 1;
    }
    return frame.value.end ? steps.length : partial;
});
const active = ref(0);
const playing = ref(false);
let timer: ReturnType<typeof setInterval> | undefined;
function show(i: number): void {
    active.value = i;
    clearInterval(timer);
    playing.value = false;
}
function play(): void {
    if (playing.value) {
        show(active.value);
        return;
    }
    show(0);
    playing.value = true;
    timer = setInterval(() => {
        if (++active.value >= available.value - 1) {
            show(available.value - 1);
        }
    }, interval);
}
watch(
    [() => layer, () => pass, available],
    () => {
        show(Math.max(0, available.value - 1));
    },
    {
        immediate: true,
    },
);
onBeforeUnmount(() => {
    clearInterval(timer);
});
const operation = computed(() => steps[active.value] ?? steps[0]);
function expand(): void {
    emit("expand", operation.value[0]);
}
</script>
<template>
    <div class="row between">
        <h2>Путь данных · слой {{ layer }} из {{ count }}</h2>
        <button type="button" :disabled="available < 2" @click="play">
            {{ playing ? "Пауза схемы" : "▶ Показать по шагам" }}
        </button>
    </div>
    <div class="path">
        <button
            v-for="(node, i) in steps"
            :key="node[0]"
            type="button"
            :disabled="i >= available"
            :aria-pressed="active === i"
            :class="{ playing: playing && i === active }"
            @click="() => show(i)"
        >
            {{ node[1] }}
        </button>
    </div>
    <p v-if="!available">
        Запустите модель. Когда появится запись слоя, можно будет пройти по операциям.
    </p>
    <p v-else-if="frame?.bypass">Слой пропущен. Вход передан напрямую.</p>
    <p v-else>
        {{ operation[2] }}
        <TermHint v-if="operation[0] === 'q'" key="term-hint-1" name="qkv" />
        <TermHint v-else-if="operation[0] === 'neurons'" key="term-hint-2" name="mlp" />
        <TermHint v-else-if="operation[0] === 'norm'" key="term-hint-3" name="norm" />
        <button type="button" class="link" @click="expand">Раскрыть числа →</button>
    </p>
    <small
        >Показ по шагам — замедленная схема уже вычисленных операций. Он не ставит модель на
        паузу.</small
    >
</template>
<style scoped>
.path {
    display: grid;
    grid-template-columns: repeat(8, 1fr);
    gap: 10px;
    margin: 14px 0;
}
.path button {
    position: relative;
    padding: 10px 4px;
    min-width: 0;
}
.path button:not(:last-child)::after {
    content: "›";
    position: absolute;
    right: -8px;
    color: var(--color-muted);
}
.path button:nth-child(4)::after {
    content: none;
}
.path .playing::before {
    content: "";
    position: absolute;
    background: var(--color-bar);
    width: 8px;
    height: 8px;
    border-radius: 50%;
    left: 0;
    bottom: -4px;
    animation: pass 1.3s linear;
}
@keyframes pass {
    to {
        left: 95%;
    }
}
@media (prefers-reduced-motion: reduce) {
    .path .playing::before {
        animation: none;
    }
}
@media (max-width: 850px) {
    .path {
        grid-template-columns: repeat(4, 1fr);
    }
}
</style>
