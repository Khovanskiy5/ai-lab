<script setup lang="ts">
import type { Run } from "../../../../contracts/trace";
import { session } from "../../model/session";

defineProps<{
    /** Закреплённый запуск, из которого переносится вектор. */
    reference: Run;
}>();
const {
    width,
    patch_offset: source,
    limit,
    patch_layer: patch,
    disabled_layer: disabled,
    layer_count: layers,
} = session();
</script>
<template>
    <details class="transfer">
        <summary>Перенести состояние из закреплённого запуска</summary>
        <p>
            Поменяйте одно слово и сначала запустите без переноса. Затем подставьте выход одного
            слоя для последней позиции из закреплённой фразы. Сравните результат при той же новой
            фразе. Это замена всего вектора из {{ width }} чисел, не обучение.
        </p>
        <div class="row">
            <label
                >Источник
                <select v-model="source">
                    <option
                        v-for="(pass, i) in reference.passes.slice(0, limit)"
                        :key="i"
                        :value="i"
                        :disabled="!pass.target"
                    >
                        {{ `Шаг ${i + 1} · ${pass.target}` }}
                    </option>
                </select></label
            >
            <label
                >После слоя
                <select v-model="patch" :disabled="Boolean(disabled)">
                    <option :value="0">Без переноса</option>
                    <option v-for="i in layers" :key="i" :value="i">{{ i }}</option>
                </select></label
            >
            <span v-if="disabled">Сначала отключите эксперимент с удалением.</span>
        </div>
        <p>
            Перенос действует один раз на том же шаге генерации. После последнего слоя он просто
            копирует итоговое распределение. Для проверки выберите более ранний слой.
        </p>
    </details>
</template>
