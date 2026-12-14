<script setup lang="ts">
import { computed } from "vue";

import { decimal } from "../../../contracts/lab";
import { type Atlas, peakContext } from "../model/atlas";
import type { Trial } from "../model/attribution";
import NeuronChecks from "./neuron-checks.vue";

const { atlas, trial } = defineProps<{
    /** Группы нейронов на выборке. */ atlas: Atlas;
    /** Вмешательство в выбранный признак. */ trial: Trial;
    /** Нельзя повторить опыт. */ blocked: boolean;
}>();
const emit = defineEmits<{ choose: [index: number] }>();
const groups = computed(() =>
    atlas.groups.map((group) => ({
        ...group,
        context: peakContext(trial.tokens, group.peak),
        choice: trial.choices[group.index],
    })),
);
</script>

<template>
    <h3>Группы по профилям активаций · слой {{ trial.layer }}</h3>
    <p>
        Профиль — активации на всех {{ trial.distribution.values.length }} позициях выборки. Каждый
        нейрон отнесён к признаку с наибольшим по модулю косинусом между профилями. Минус означает
        противоположный отклик. Без ненулевого сходства: {{ atlas.unassigned }}. Даже лучший
        результат может быть слабым.
    </p>
    <p>
        Показаны до трёх ближайших нейронов каждой группы с их косинусами и контекст до пика
        признака включительно. Нажмите номер признака, чтобы повторить вмешательство и проверку.
    </p>
    <NeuronChecks v-if="trial.checks?.length" :checks="trial.checks" />
    <p v-else>
        Добавьте отложенные пары в форме, чтобы проверить гипотезу о признаке №{{ trial.index }}.
    </p>
    <div class="scroll">
        <table aria-label="Признаки словаря и группы нейронов">
            <thead>
                <tr>
                    <th>Признак</th>
                    <th>Нейронов</th>
                    <th v-if="atlas.neuron !== null">Косинус с №{{ atlas.neuron }}</th>
                    <th>Ближайшие нейроны</th>
                    <th>Пик на выборке</th>
                    <th>В конце прогноза</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="group in groups" :key="group.index">
                    <th>
                        <button
                            type="button"
                            :disabled="blocked"
                            :aria-pressed="trial.index === group.index"
                            @click="() => emit('choose', group.index)"
                        >
                            №{{ group.index }}
                        </button>
                    </th>
                    <td>{{ group.count }}</td>
                    <td v-if="group.anchor !== null">{{ decimal(group.anchor) }}</td>
                    <td>
                        <div v-for="member in group.members" :key="member.index">
                            №{{ member.index }} · {{ decimal(member.cosine) }}
                        </div>
                    </td>
                    <td>
                        <template v-if="group.context && group.choice">
                            {{ group.context.prefix }}«{{ group.context.token }}» ·
                            {{ decimal(group.choice.peak) }}
                        </template>
                        <span v-else>Не сработал</span>
                    </td>
                    <td>{{ group.choice && decimal(group.choice.last) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../../styles/tables.css"></style>
<style scoped>
th,
td {
    white-space: normal;
    text-align: start;
}
</style>
