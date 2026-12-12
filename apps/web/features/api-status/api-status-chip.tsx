"use client";

import { Chip } from "@heroui/react";

/** Displays the backend health status as a HeroUI chip. */
export function ApiStatusChip({ available }: { available: boolean }) {
  return (
    <Chip color={available ? "success" : "warning"} variant="soft">
      {available ? "API доступен" : "API недоступен"}
    </Chip>
  );
}
