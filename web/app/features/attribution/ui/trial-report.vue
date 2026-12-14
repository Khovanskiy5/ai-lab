<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import type { Trial } from "../model/attribution";

defineProps<{
    /** Результат вмешательства в MLP. */ trial: Trial;
}>();
</script>

<template>
    <p>
        Слой {{ trial.layer }} · {{ trial.sae ? "признак" : "нейрон" }} №{{ trial.index }} · ×{{
            decimal(trial.factor)
        }}
        · {{ trial.scope === "all" ? "все позиции" : "последняя позиция" }}. Активация в конце
        фразы: {{ decimal(trial.last) }}. Норма изменения входа проекции:
        {{ decimal(trial.change_norm) }}.
    </p>
    <div class="scroll">
        <table aria-label="Прогноз до и после вмешательства">
            <thead>
                <tr>
                    <th>Прогноз</th>
                    <th>До</th>
                    <th>После</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <th>Вероятность цели</th>
                    <td>{{ percent(trial.before.probability) }}</td>
                    <td>{{ percent(trial.after.probability) }}</td>
                </tr>
                <tr>
                    <th>Логит цели</th>
                    <td>{{ decimal(trial.before.logit) }}</td>
                    <td>{{ decimal(trial.after.logit) }}</td>
                </tr>
                <tr>
                    <th>Место цели</th>
                    <td>{{ trial.before.rank }}</td>
                    <td>{{ trial.after.rank }}</td>
                </tr>
                <tr>
                    <th>Лидер</th>
                    <td>{{ trial.before.leader }}</td>
                    <td>{{ trial.after.leader }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <p v-if="trial.factor === 1">Контроль: множитель 1 оставляет исходный вектор без изменений.</p>
    <p v-else-if="trial.change_norm === 0">
        На выбранных позициях активация нулевая. Вмешательство ничего не изменило.
    </p>
    <p v-else>
        Изменение логита цели:
        <b>{{ decimal(trial.after.logit - trial.before.logit) }}</b
        >.
    </p>
    <p v-if="trial.sae">
        К исходному вектору добавлена только разница во вкладе признака. Остаток реконструкции
        сохранён. Остальные признаки при этом не кодируются заново.
    </p>
</template>

<style scoped src="../../../styles/tables.css"></style>
