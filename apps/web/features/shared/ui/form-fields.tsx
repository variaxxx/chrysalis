"use client";

import { Xmark } from "@gravity-ui/icons";
import { Chip, ComboBox, Input, Label, ListBox, Select } from "@heroui/react";
import { useId, useRef, useState } from "react";

type Option = { id: string; label: string };
const fieldSurface = "h-11 min-h-11 rounded-xl border border-slate-200/80 bg-slate-100 px-3 py-0 text-sm shadow-none hover:bg-slate-200/70";
const popoverClass = "max-h-64 rounded-xl bg-white shadow-lg";

type ChoiceProps = {
  label: string;
  name: string;
  options: Option[];
  value: string;
};

/** Renders a HeroUI selector for a short list of choices. */
export function ChoiceField({ label, name, options, value, onChange, error, triggerClassName = fieldSurface }: ChoiceProps & {
  onChange?: (key: string) => void;
  error?: string;
  triggerClassName?: string;
}) {
  return (
    <Select fullWidth name={name} isInvalid={Boolean(error)}
      defaultSelectedKey={onChange ? undefined : value}
      selectedKey={onChange ? value : undefined}
      onSelectionChange={onChange ? (key) => { if (typeof key === "string") onChange(key); } : undefined}>
      <Label className="text-sm font-medium">{label}</Label>
      <Select.Trigger className={`${triggerClassName} items-center`}>
        <Select.Value />
        <Select.Indicator />
      </Select.Trigger>
      <Select.Popover className={popoverClass}>
        <ListBox items={options}>
          {(item) => <ListBox.Item id={item.id} textValue={item.label}>{item.label}<ListBox.ItemIndicator /></ListBox.Item>}
        </ListBox>
      </Select.Popover>
      {error && <p slot="errorMessage" role="alert" className="mt-1 text-sm text-red-700">{error}</p>}
    </Select>
  );
}

/** Offers searchable, validated choices from the profile catalogs. */
export function SearchChoiceField({ label, name, options, value }: ChoiceProps) {
  return (
    <ComboBox fullWidth name={name} defaultItems={options} defaultSelectedKey={value} menuTrigger="input">
      <Label className="text-sm font-medium">{label}</Label>
      <ComboBox.InputGroup className="h-11">
        <Input className={fieldSurface} placeholder={`Search ${label.toLowerCase()}`} />
        <ComboBox.Trigger />
      </ComboBox.InputGroup>
      <ComboBox.Popover className={popoverClass}>
        <ListBox renderEmptyState={() => <span className="px-3 py-2 text-sm text-slate-600">No matching options</span>}>
          {(item: Option) => <ListBox.Item id={item.id} textValue={item.label}>{item.label}<ListBox.ItemIndicator /></ListBox.Item>}
        </ListBox>
      </ComboBox.Popover>
    </ComboBox>
  );
}

/** Commits tags on Enter and submits each tag as a separate value. */
export function TagsField({ initialTags }: { initialTags: string[] }) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [tags, setTags] = useState(initialTags);
  const [draft, setDraft] = useState("");

  return (
    <div className="min-w-0 sm:col-span-2">
      <label htmlFor={id} className="text-sm font-medium">Tags</label>
      <div className="mt-1 flex min-h-11 flex-wrap items-center gap-1.5 rounded-xl border border-slate-200/80 bg-slate-100 px-2.5 py-1.5 focus-within:ring-2 focus-within:ring-blue-500">
        {tags.map((tag) => (
          <Chip key={tag} className="max-w-full gap-1 rounded-md bg-white py-0.5 pl-2 pr-1 text-slate-800 shadow-none">
            <Chip.Label className="max-w-56 truncate" title={tag}>{tag}</Chip.Label>
            <button type="button" aria-label={`Remove tag ${tag}`}
              className="grid size-6 shrink-0 place-items-center rounded text-slate-500 hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-blue-600"
              onClick={() => {
                setTags((current) => current.filter((entry) => entry !== tag));
                input.current?.focus();
              }}>
              <Xmark className="size-3.5" aria-hidden="true" />
            </button>
            <input type="hidden" name="tags" value={tag} />
          </Chip>
        ))}
        <input ref={input} id={id} value={draft} maxLength={64} placeholder="Add a tag"
          autoComplete="off" aria-describedby={`${id}-help`}
          className="min-w-28 flex-1 bg-transparent px-1 py-1 text-sm outline-none placeholder:text-slate-500"
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key !== "Enter" || event.nativeEvent.isComposing) return;
            event.preventDefault();
            const value = draft.trim();
            if (value) setTags((current) => current.includes(value) ? current : [...current, value]);
            setDraft("");
          }} />
      </div>
      <p id={`${id}-help`} className="mt-1.5 text-xs text-slate-500">Press Enter to add a tag.</p>
    </div>
  );
}
