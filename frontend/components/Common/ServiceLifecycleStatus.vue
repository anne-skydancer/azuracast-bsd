<template>
    <div v-if="state" class="small mt-1" aria-live="polite">
        <p class="mb-1">{{ message }}</p>
        <p v-if="ready == null && state.phase === 'alive'" class="mb-1 text-body-secondary">
            {{ $gettext('Service readiness has not been checked.') }}
        </p>
        <p v-if="ready === false && state.phase === 'alive'" class="mb-1 text-warning">
            {{ $gettext('The process is running, but its control interface is not ready.') }}
        </p>
    </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { ApiNativeLifecycleStatus } from "~/entities/ApiInterfaces.ts";
import { useTranslate } from "~/vendor/gettext";

const props = withDefaults(
    defineProps<{
        state?: ApiNativeLifecycleStatus | null;
        ready?: boolean | null;
    }>(),
    { ready: null },
);
const { $gettext } = useTranslate();
const message = computed(() => {
    switch (props.state?.phase) {
        case "alive":
            return $gettext(
                "The service process is running. Readiness is reported separately.",
            );
        case "stopped":
            return $gettext("Intentionally stopped.");
        case "unregistered":
            return $gettext("No local service has been started.");
        case "retry_wait":
            return $gettext("Waiting for a bounded recovery attempt.");
        case "restart_limit_reached":
            return $gettext(
                "Recovery limit reached. Review the logs before restarting.",
            );
        case "stop_pending":
            return $gettext(
                "Shutdown is pending. A replacement has not been started.",
            );
        case "orphaned":
            return $gettext(
                "The process owner exited. Stop the service before starting a replacement.",
            );
        case "ownership_unknown":
            return $gettext(
                "Process ownership could not be confirmed. Control remains restricted.",
            );
        case "owner_exited":
            return $gettext("The service process has exited.");
        case "externally_managed":
            return $gettext("Managed outside this application.");
        case "authenticated_ready":
            return $gettext("Dependency authentication is working.");
        case "dependency_unavailable":
            return $gettext("Dependency authentication or readiness failed.");
        default:
            return $gettext("Service status is pending.");
    }
});
</script>
