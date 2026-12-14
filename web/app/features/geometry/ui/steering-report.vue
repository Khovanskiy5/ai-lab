<script setup lang="ts">
import { computed } from "vue";

import { degrees, type Steering } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import { shift } from "../model/vectors";
import VectorScene from "./vector-scene.vue";

const { steering } = defineProps<{
    /** Изменение состояния и прогноза при сдвиге. */
    steering: Steering;
}>();
const arrows = computed(() => shift(steering));
</script>

<template>
    <h3>«{{ steering.prompt }}» · слой {{ steering.layer }} · сдвиг {{ steering.strength }} %</h3>
    <p>
        Оцениваем <code>{{ steering.target.tokens[0] }}</code> (ID {{ steering.target.ids[0] }}).
        <span v-if="steering.target.tokens.length > 1"
            >Это лишь первый токен из {{ steering.target.tokens.join(" · ") }}, не целое
            слово.</span
        >
    </p>
    <div class="grid">
        <VectorScene :arrows="arrows" title="Состояние до и после добавления направления" />
        <div>
            <h3>
                Вероятность {{ steering.target.tokens[0] }}:
                {{ percent(steering.before.probability) }} →
                {{ percent(steering.after.probability) }}
            </h3>
            <table>
                <thead>
                    <tr>
                        <th>Прогноз</th>
                        <th>До</th>
                        <th>После</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <th>Лидер</th>
                        <td>{{ steering.before.leader }}</td>
                        <td>{{ steering.after.leader }}</td>
                    </tr>
                    <tr>
                        <th>Место токена</th>
                        <td>{{ steering.before.rank }}</td>
                        <td>{{ steering.after.rank }}</td>
                    </tr>
                    <tr>
                        <th>Логит</th>
                        <td>{{ decimal(steering.before.logit) }}</td>
                        <td>{{ decimal(steering.after.logit) }}</td>
                    </tr>
                </tbody>
            </table>
            <p>
                Длина состояния {{ decimal(steering.length) }}. Длина добавки
                {{ decimal(steering.change) }}. Вектор повернулся на
                <b>{{ degrees(steering.turn) }}</b
                >.
            </p>
            <p>
                Оранжевая стрелка показывает направление токена и для наглядности имеет длину
                исходного состояния. При малом сдвиге стрелки до и после почти совпадают. Сдвиг 0 %
                — проверка без изменения.
            </p>
        </div>
    </div>
</template>
