export type ListOption = { value: string; label: string };
export type ListField = { name: string; label: string; options: ListOption[] };
export type SearchParams = Record<string, string | string[] | undefined>;

/** Validates URL parameters before forwarding them to the API. */
export function listQuery(query: SearchParams, fields: ListField[], sorts: string[]) {
  const values = new URLSearchParams();
  const term = typeof query.q === "string" ? query.q.trim() : "";
  if (term && !term.includes("\0") && Array.from(term).length <= 256) values.set("q", term);
  for (const { name, options } of fields) {
    const value = query[name];
    if (typeof value === "string" && options.some((option) => option.value === value)) values.set(name, value);
  }
  if (typeof query.sort === "string" && sorts.includes(query.sort)) values.set("sort", query.sort);
  if (query.order === "asc" || query.order === "desc") values.set("order", query.order);
  return values;
}

/** Appends list parameters to a local route. */
export function withListQuery(href: string, values: URLSearchParams) {
  const [path, search] = href.split("?");
  const query = new URLSearchParams(search);
  values.forEach((value, key) => query.set(key, value));
  return query.size ? `${path}?${query}` : path;
}
