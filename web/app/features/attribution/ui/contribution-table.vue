<script setup lang="ts">
import { computed } from "vue";

import { decimal } from "../../../contracts/lab";
import { type Measure, measures } from "../model/attribution";
import type { Bar } from "../model/bars";

const { bars, ...axis } = defineProps<{
    /** Строки с точными значениями и подсказками. */ bars: Bar[];
    /** Выбранная мера вклада. */ measure: Measure;
    /** Показываем распределение активаций. */ trial: boolean;
    /** Ноль находится посередине шкалы. */ signed: boolean;
}>();
const full = 100;
const maximum = computed(() => Math.max(0, ...bars.map((row) => Math.abs(row.value))));
function extent(value: number): string {
    const width = axis.signed ? full / 2 : full;
    const ratio = maximum.value === 0 ? 0 : Math.abs(value) / maximum.value;
    return `${String(ratio * width)}%`;
}
</script>

<template>
    <table
        class="bars"
        :aria-label="axis.trial ? 'Распределение активаций' : measures[axis.measure]"
    >
        <thead>
            <tr>
                <th>{{ axis.trial ? "Интервал" : "Позиция · токен" }}</th>
                <th>
                    <span class="axis"
                        ><span>{{ axis.signed ? decimal(-maximum) : 0 }}</span
                        ><span v-if="axis.signed">0</span><span>{{ decimal(maximum) }}</span></span
                    >
                </th>
                <th>{{ axis.trial ? "Число" : "Значение" }}</th>
            </tr>
        </thead>
        <tbody>
            <tr v-for="(bar, i) in bars" :key="i" tabindex="0">
                <th scope="row">{{ bar.name }}</th>
                <td class="plot">
                    <svg
                        class="track"
                        :class="{ signed: axis.signed, negative: bar.value < 0 }"
                        width="100%"
                        height="22"
                        aria-hidden="true"
                    >
                        <line :x1="axis.signed ? '50%' : 0" :x2="axis.signed ? '50%' : 0" y2="22" />
                        <rect y="5" :width="extent(bar.value)" height="12" />
                    </svg>
                    <span class="hint" aria-hidden="true">{{ bar.name }} · {{ bar.detail }}</span>
                </td>
                <td>{{ decimal(bar.value) }}</td>
            </tr>
        </tbody>
    </table>
</template>

<style scoped src="../../../styles/tables.css"></style>

<style scoped src="../styles/bars.css"></style>
