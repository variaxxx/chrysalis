import { redirect } from "next/navigation";

/** Opens the default workspace section after sign-in. */
export default function HomePage() {
  redirect("/profiles");
}
