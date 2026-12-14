<script setup lang="ts">
import { computed, shallowRef, watch } from "vue";

import { percent } from "../../../contracts/trace";
import type { Patch, Prediction, Selection } from "../model/context";
import { change, signed } from "../model/numbers";
import PatchCell from "./patch-cell.vue";

const selection = defineModel<Selection>({ required: true });
const { map } = defineProps<{
    /** Карта изменений прогноза. */ map: Patch;
}>();
const preview = shallowRef<Selection & { cell: Prediction }>();
function clear(): void {
    preview.value = undefined;
}
watch(() => map, clear);
const limit = computed(() =>
    Math.max(
        0,
        ...map.rows.flatMap((row) => row.cells.map((cell) => Math.abs(change(cell, map.base)))),
    ),
);
function display(value: (Selection & { cell: Prediction }) | undefined): void {
    preview.value = value;
}
</script>

<template>
    <div class="row scale">
        <span>{{ signed(-limit) }}</span
        ><span class="row midpoint">0</span><span>{{ signed(limit) }} п. п.</span>
    </div>
    <div class="preview">
        <template v-if="preview">
            Изменение: <b>{{ signed(change(preview.cell, map.base)) }} п. п.</b>, слой
            {{ preview.layer }}, позиция {{ preview.position }} ·
            {{ percent(preview.cell.probability) }} · место {{ preview.cell.rank }} · лидер
            {{ preview.cell.leader }}
        </template>
        <template v-else
            >Наведите на ячейку или перейдите к ней клавишей Tab, чтобы увидеть прогноз.</template
        >
    </div>
    <div class="scroll">
        <table class="heat">
            <thead>
                <tr>
                    <th>Слой<br />A<br />B</th>
                    <th v-for="(token, i) in map.tokens_a" :key="i">
                        {{ i + 1 }}<br />{{ token }}<br />{{ map.tokens_b[i] }}
                    </th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="row in map.rows" :key="row.layer">
                    <th>{{ row.layer }}</th>
                    <td v-for="(cell, i) in row.cells" :key="i">
                        <PatchCell
                            v-model="selection"
                            :point="{ layer: row.layer, position: i + 1 }"
                            :cell="cell"
                            :delta="change(cell, map.base)"
                            :limit="limit"
                            @preview="display"
                        />
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../../styles/tables.css"></style>

<style scoped src="../styles/heat.css"></style>
