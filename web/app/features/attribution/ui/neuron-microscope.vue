<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import type { Trial } from "../model/attribution";
import type { Microscope } from "../model/microscope";
import NeuronChecks from "./neuron-checks.vue";
import NeuronWeights from "./neuron-weights.vue";

const { trial } = defineProps<{
    /** Вмешательство и его цель. */ trial: Trial;
    /** Показания на последней позиции. */ probe: Microscope;
    /** Другой запуск сейчас недоступен. */ blocked: boolean;
}>();
const emit = defineEmits<{ choose: [index: number]; atlas: [index: number] }>();
function openAtlas(): void {
    emit("atlas", trial.index);
}
const readings = [
    ["gate", "Управляющая ветвь · gate"],
    ["silu", "После нелинейности · SiLU(gate)"],
    ["up", "Ветвь значения · up"],
    ["activation", "Активация перед выходной проекцией"],
    ["norm", "Длина слагаемого в выходе MLP"],
] as const;
</script>
<template>
    <section>
        <div class="row between">
            <h3>Микроскоп · слой {{ trial.layer }}, нейрон №{{ trial.index }}</h3>
            <button type="button" :disabled="blocked" @click="openAtlas">
                Найти группу нейрона в атласе
            </button>
            <a
                :href="`?lesson=features&layer=${trial.layer}&neuron=${trial.index}`"
                target="_blank"
                rel="noopener noreferrer"
                >Ссылка на этот нейрон</a
            >
        </div>
        <p>
            На последней позиции две ветви читают один вход. Значение up умножается на SiLU(gate).
            Множитель ×{{ decimal(trial.factor) }} применяется к произведению, а не к самим весам.
        </p>
        <div class="scroll">
            <table aria-label="Ветви нейрона до вмешательства и после него">
                <thead>
                    <tr>
                        <th>Измерение</th>
                        <th>До</th>
                        <th>После</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="[key, title] in readings" :key="key">
                        <th>{{ title }}</th>
                        <td>{{ decimal(probe.original[key]) }}</td>
                        <td>{{ decimal(probe.altered[key]) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <NeuronWeights :probe="probe" />
        <h3>Похожие нейроны на этой выборке</h3>
        <p>
            Косинус между списками активаций по всем позициям: чем ближе к 1, тем сходнее отклик, но
            это не доказывает одинаковую функцию. Нажмите номер для пересчёта.
        </p>
        <div v-if="probe.similar.length" class="row">
            <button
                v-for="item in probe.similar"
                :key="item.index"
                type="button"
                :disabled="blocked"
                @click="() => emit('choose', item.index)"
            >
                №{{ item.index }} · {{ decimal(item.cosine) }}
            </button>
        </div>
        <p v-else>Для сравнения нужны ненулевые профили активаций.</p>
        <NeuronChecks v-if="trial.checks?.length" :checks="trial.checks" />
    </section>
</template>
<style scoped src="../../../styles/tables.css"></style>
<style scoped>
a {
    color: var(--color-action);
}
th {
    white-space: normal;
}
</style>
