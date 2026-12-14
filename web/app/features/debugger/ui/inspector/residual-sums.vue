<script setup lang="ts">
import { type Frame, type Snapshot } from "../../../../contracts/trace";

defineProps<{
    /** Снимок тензоров выбранного слоя. */
    data: Snapshot;
    /** Запись вычислений слоя для текущего токена. */
    frame: Frame;
    /** Индекс координаты выбранного вектора. */
    coord: number;
}>();
function n(value: number): string {
    return value.toLocaleString("ru-RU", { maximumSignificantDigits: 6 });
}
</script>
<template>
    <h3>Две суммы · координата {{ coord % data.before.length }}</h3>
    <template v-for="i in [coord % data.before.length]" :key="i">
        <p>
            Вход + внимание: {{ n(data.before[i]!) }} + ({{ n(data.attention_out?.[i] ?? 0) }}) ≈
            <b>{{ n(data.middle?.[i] ?? 0) }}</b>
        </p>
        <p v-if="data.mlp_out && data.end">
            Первая сумма + MLP: {{ n(data.middle?.[i] ?? 0) }} + ({{ n(data.mlp_out[i]!) }}) ≈
            <b>{{ n((data.middle?.[i] ?? 0) + data.mlp_out[i]!) }}</b
            >.
            <span v-if="frame.patched">После переноса вместо неё: {{ n(data.end[i]!) }}.</span>
        </p>
    </template>
</template>
