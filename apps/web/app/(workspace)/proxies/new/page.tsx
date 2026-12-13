import { redirect } from "next/navigation";

/** Opens the create dialog above the proxy registry. */
export default function NewProxyPage() {
  redirect("/proxies?dialog=new");
}
