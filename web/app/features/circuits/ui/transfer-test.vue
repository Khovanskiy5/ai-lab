<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { percent } from "../../../contracts/trace";
import { session } from "../../debugger/model/session";
import { number, type Pair, type Patch } from "../model/results";

const head = defineModel<number>({ required: true });
const {
    data,
    layer,
    step,
    ready: isReady,
} = defineProps<{
    /** Синхронная запись. */
    data: Pair;
    /** Выбранный блок. */
    layer: number;
    /** Позиция на общей шкале. */
    step: number;
    /** Разрешён запуск вмешательства. */
    ready: boolean;
}>();
const emit = defineEmits<{ transfer: [patch: Patch] }>();
const { neurons } = session();
const units = computed(() => data.units[layer - 1] ?? []);
const differences = computed(() => data.heads[layer - 1] ?? []);
const neuron = ref(0);
const valid = computed(
    () => Number.isInteger(neuron.value) && neuron.value >= 0 && neuron.value < neurons.value,
);
const labels = ["Б без изменений", "Только голова", "Только нейрон", "Оба вместе"];
const trial = computed(() => data.transfer);
watch(
    [units, () => layer],
    () => {
        neuron.value =
            data.transfer?.layer === layer ? data.transfer.neuron : (units.value[0]?.index ?? 0);
    },
    { immediate: true },
);
function transfer(): void {
    emit("transfer", { layer, head: head.value, neuron: neuron.value });
}
</script>
<template>
    <h3>Чем отличаются последние позиции?</h3>
    <p>
        Головы: расстояние между их выходными векторами до общей проекции. Выберите голову для обеих
        карт.
    </p>
    <div class="row">
        <button
            v-for="(distance, i) in differences"
            :key="i"
            type="button"
            :aria-pressed="head === i + 1"
            @click="() => (head = i + 1)"
        >
            № {{ i + 1 }} · {{ number(distance) }}
        </button>
    </div>
    <template v-if="step % 2 === 0">
        <p>Восемь самых разных активаций MLP: номер нейрона и значения А → Б.</p>
        <div class="row">
            <button
                v-for="unit in units"
                :key="unit.index"
                type="button"
                :aria-pressed="neuron === unit.index"
                @click="() => (neuron = unit.index)"
            >
                № {{ unit.index }} · {{ number(unit.left) }} → {{ number(unit.right) }}
            </button>
        </div>
        <p>
            Проверить вклад: в новых проходах Б на слое {{ layer }} подставить выход головы
            {{ head }} и активацию нейрона из А до их проекций. Меняем только последнюю позицию.
        </p>
        <div class="row">
            <label
                >Нейрон <input v-model.number="neuron" type="number" min="0" :max="neurons - 1"
            /></label>
            <button type="button" :disabled="!isReady || !valid" @click="transfer">
                Проверить перенос А → Б
            </button>
        </div>
    </template>
    <p v-else>Сделайте шаг вперёд, чтобы сравнить нейроны и проверить перенос.</p>
    <div v-if="trial" class="compare">
        <b
            >Последний перенос · слой {{ trial.layer }}, голова {{ trial.head }}, нейрон №
            {{ trial.neuron }}</b
        >
        <p>Вероятность лидера А «{{ data.left.leaders.at(-1) }}» на входе Б:</p>
        <div v-for="(score, i) in trial.scores" :key="i">
            {{ labels[i] }}: {{ percent(score) }} · лидер {{ trial.leaders[i] }}
        </div>
    </div>
</template>
