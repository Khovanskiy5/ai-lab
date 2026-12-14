<script setup lang="ts">
import { computed, ref } from "vue";

import { session } from "../../model/session";

const { neurons, paused, follow, frame, edit } = session();
const maximum = 100;
const neuron = ref(0);
const value = ref(0);
const valid = computed(
    () =>
        Number.isInteger(neuron.value) &&
        neuron.value >= 0 &&
        neuron.value < neurons.value &&
        Number.isFinite(value.value) &&
        Math.abs(value.value) <= maximum,
);
const editable = computed(
    () => paused.value && follow.value && frame.value?.middle && !frame.value.end,
);
function apply(): void {
    edit(neuron.value, value.value);
}
</script>
<template>
    <details :hidden="!frame || frame.bypass" class="options">
        <summary>Изменить одну активацию MLP</summary>
        <p>
            Начните с паузы или остановитесь после внимания. Выберите номер нейрона. На следующем
            шаге мы заменим одно число перед выходной проекцией MLP. Меняется только последняя
            позиция текущего прохода.
        </p>
        <div v-if="editable" class="row">
            <label
                >Нейрон
                <input v-model.number="neuron" type="number" min="0" :max="neurons - 1" /></label
            ><label
                >Значение
                <input
                    v-model.number="value"
                    type="number"
                    :min="-maximum"
                    :max="maximum"
                    step="0.1" /></label
            ><button type="button" :disabled="!valid" @click="apply">Заменить и сделать шаг</button>
        </div>
        <p v-else>
            Нужна пауза после внимания на текущем шаге, до MLP. При просмотре истории нажмите «К
            текущему шагу».
        </p>
    </details>
</template>
