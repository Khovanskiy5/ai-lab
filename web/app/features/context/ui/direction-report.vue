<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import type { Direction } from "../model/context";
import { signed } from "../model/numbers";

defineProps<{
    /** Проверка сдвига на отложенных парах и новой фразе. */ direction: Direction;
}>();
</script>

<template>
    <h3>Слой {{ direction.layer }} · длина средней разности {{ decimal(direction.length) }}</h3>
    <p>
        Разрыв — проекция разности пары на единичное направление. Положительный знак означает тот же
        порядок, что у средней разности. Косинус показывает согласованность направлений от −1 до 1.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Выборка</th>
                    <th>Плюс · конец</th>
                    <th>Минус · конец</th>
                    <th>Разрыв</th>
                    <th>Косинус</th>
                </tr>
            </thead>
            <tbody
                v-for="group in [
                    { name: 'Расчёт', rows: direction.train },
                    { name: 'Проверка', rows: direction.test },
                ]"
                :key="group.name"
            >
                <tr v-for="(pair, i) in group.rows" :key="i">
                    <th>{{ group.name }} {{ i + 1 }}</th>
                    <td>
                        {{ pair.plus }} <code>{{ pair.end_plus }}</code>
                    </td>
                    <td>
                        {{ pair.minus }} <code>{{ pair.end_minus }}</code>
                    </td>
                    <td>{{ signed(pair.gap) }}</td>
                    <td>
                        {{ pair.cosine === null ? "Нет направления" : signed(pair.cosine) }}
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
    <p>
        На отложенных парах разрыв положителен в
        <b
            >{{ direction.test.filter((pair) => pair.gap > 0).length }} из
            {{ direction.test.length }}</b
        >
        случаев. Эти пары не участвовали в расчёте. Этого мало, чтобы приписать оси конкретный
        смысл: могут влиять длина, слова и оформление фраз.
    </p>
    <h3>«{{ direction.prompt }}» · сила {{ signed(direction.strength) }}</h3>
    <p>
        Длина добавки {{ decimal(Math.abs(direction.strength) * direction.length) }}. Веса Qwen не
        менялись. Сравниваем вероятность исходного лидера <code>{{ direction.before.leader }}</code
        >.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Прогноз</th>
                    <th>Лидер</th>
                    <th>Вероятность лидера</th>
                    <th>Вероятность исходного</th>
                    <th>Его место</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(value, i) in [direction.before, direction.after]" :key="i">
                    <th>{{ i ? "Со сдвигом" : "Без сдвига" }}</th>
                    <td>{{ value.leader }}</td>
                    <td>{{ percent(value.confidence) }}</td>
                    <td>{{ percent(value.probability) }}</td>
                    <td>{{ value.rank }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../../styles/tables.css"></style>
