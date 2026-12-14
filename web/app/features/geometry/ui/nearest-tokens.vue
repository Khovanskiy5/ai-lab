<script setup lang="ts">
import { computed, ref } from "vue";

import { type Arithmetic, degrees } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";

const { math } = defineProps<{
    /** Сумма и её соседи в словаре. */
    math: Arithmetic;
}>();
const limit = 8;
const HALF_TURN = 180;
const exclude = ref(false);
const closest = computed(() =>
    math.closest.filter((item) => !exclude.value || !item.source).slice(0, limit),
);
function angle(score: number): string {
    return degrees((Math.acos(Math.min(1, Math.max(-1, score))) * HALF_TURN) / Math.PI);
}
</script>

<template>
    <div>
        <h3>Ближайшие токены</h3>
        <label><input v-model="exclude" type="checkbox" /> Не показывать исходные токены</label>
        <table>
            <thead>
                <tr>
                    <th>Токен</th>
                    <th>Косинус</th>
                    <th>Угол</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="item in closest" :key="item.id">
                    <th>{{ item.token }} <small v-if="item.source">исходный</small></th>
                    <td>{{ decimal(item.score) }}</td>
                    <td>{{ angle(item.score) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
