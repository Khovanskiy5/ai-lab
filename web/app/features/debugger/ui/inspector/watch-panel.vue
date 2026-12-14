<script setup lang="ts">
import { computed, ref, watch } from "vue";

import type { Sample, WatchConfig } from "../../../../contracts/lab";
import type { Run } from "../../../../contracts/trace";

const config = defineModel<WatchConfig>({ required: true });
const { run, count, neurons, disabled } = defineProps<{
    /** Запуск, для которого показываются данные. */
    run: Run | undefined;
    /** Количество слоёв модели. */
    count: number;
    /** Число нейронов в блоке MLP. */
    neurons: number;
    /** Номер слоя, выбранного для отключения, или ноль. */
    disabled: number;
}>();
const emit = defineEmits<{ inspect: [target: { offset: number; layer: number }] }>();
const threshold = ref(1);
const conditional = ref(false);
const defaults = { layer: 23, neuron: 1647 };
const maximum = 100000;
const layer = ref<number>(defaults.layer);
const neuron = ref<number>(defaults.neuron);
const valid = computed(
    () =>
        Number.isInteger(neuron.value) &&
        neuron.value >= 0 &&
        neuron.value < neurons &&
        (!conditional.value ||
            (Number.isFinite(threshold.value) &&
                threshold.value >= 0 &&
                threshold.value <= maximum)),
);
watch(
    () => config.value,
    (next) => {
        if (!next.layer) {
            return;
        }
        layer.value = next.layer;
        neuron.value = next.neuron;
        conditional.value = next.threshold !== null;
        threshold.value = next.threshold ?? 1;
    },
);
const samples = computed(() => {
    const result: { offset: number; layer: number; sample: Sample }[] = [];
    run?.passes.forEach((pass, offset) => {
        pass.layers.forEach((frame, i) => {
            if (frame.sample) {
                result.push({ offset, layer: i + 1, sample: frame.sample });
            }
        });
    });
    return result;
});
function enable(): void {
    config.value = {
        layer: layer.value,
        neuron: neuron.value,
        threshold: conditional.value ? threshold.value : null,
    };
}
function disable(): void {
    config.value = { layer: 0, neuron: 0, threshold: null };
}
</script>
<template>
    <details :open="Boolean(config.layer)">
        <summary>
            Наблюдение за нейроном ·
            {{ config.layer ? `слой ${config.layer}, №${config.neuron}` : "выключено" }}
        </summary>
        <p>
            Записываем активацию одного нейрона перед выходной матрицей MLP на каждом новом токене.
            Изменения действуют с ближайшего ещё не пройденного слоя. Порог проверяется после блока,
            а не до вычисления.
        </p>
        <div class="row">
            <label
                >Слой
                <select v-model="layer">
                    <option v-for="n in count" :key="n" :value="n">{{ n }}</option>
                </select></label
            ><label
                >Нейрон
                <input v-model.number="neuron" type="number" min="0" :max="neurons - 1" /></label
            ><label
                ><input v-model="conditional" type="checkbox" /> Пауза, если |активация| ≥ </label
            ><input
                v-model.number="threshold"
                aria-label="Порог активации"
                type="number"
                :disabled="!conditional"
                step="0.1"
                min="0"
                :max="maximum"
            /><button type="button" :disabled="!valid" @click="enable">Применить наблюдение</button
            ><button type="button" @click="disable">Выключить</button>
        </div>
        <p v-if="config.layer">
            Слой {{ config.layer }}, №{{ config.neuron }} ·
            {{
                config.threshold === null
                    ? "только запись"
                    : `пауза при модуле от ${config.threshold}`
            }}.
            {{ config.layer === disabled ? "Если отключён весь слой, данных не будет." : "" }}
        </p>
        <div class="row">
            <button
                v-for="item in samples"
                :key="item.offset"
                type="button"
                @click="() => emit('inspect', { offset: item.offset, layer: item.layer })"
            >
                Шаг {{ item.offset + 1 }} · слой {{ item.layer }} · №{{ item.sample.neuron }}:
                {{ item.sample.value.toPrecision(5) }}
                {{ item.sample.hit ? "· порог достигнут" : "" }}
            </button>
        </div>
    </details>
</template>
