import { redirect } from "next/navigation";

/** Opens the edit dialog above the proxy card. */
export default async function EditProxyPage({ params }: { params: Promise<{ id: string }> }) {
  redirect(`/proxies/${encodeURIComponent((await params).id)}?dialog=edit`);
}
