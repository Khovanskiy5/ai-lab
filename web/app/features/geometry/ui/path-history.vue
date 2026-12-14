<script setup lang="ts">
import { type Candidate, degrees, type Trajectory } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import { at, stage } from "../model/vectors";

defineProps<{
    /** Длины состояний и повороты. */
    data: Trajectory;
    /** Выбранное направление. */
    candidate: Candidate;
}>();
const emit = defineEmits<{ seek: [index: number] }>();
</script>

<template>
    <details class="scroll">
        <summary>Все этапы для {{ candidate.tokens[0] }} и углы поворота</summary>

        <table>
            <thead>
                <tr>
                    <th>Этап</th>
                    <th>Длина</th>
                    <th>Поворот</th>
                    <th>Угол к токену</th>
                    <th>Логит</th>
                    <th>Шанс</th>
                    <th>Место</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(length, i) in data.lengths" :key="i">
                    <th>
                        <button type="button" class="link" @click="() => emit('seek', i)">
                            {{ stage(i) }}
                        </button>
                    </th>
                    <td>{{ decimal(length) }}</td>
                    <td>{{ i ? degrees(at(data.turns, i - 1)) : "—" }}</td>
                    <td>{{ degrees(at(candidate.angles, i)) }}</td>
                    <td>{{ decimal(at(candidate.logits, i)) }}</td>
                    <td>{{ percent(at(candidate.probabilities, i)) }}</td>
                    <td>{{ candidate.ranks[i] }}</td>
                </tr>
            </tbody>
        </table>
    </details>
</template>
