import Link from "next/link";
import { statusPageClasses as styles } from "../features/shared/ui/status-page-style";

/** Renders the missing-page state with a single link back to profiles. */
export default function NotFound() {
  return (
    <section className={styles.container} aria-labelledby="not-found-title">
      <div className={styles.content}>
        <p className={styles.code} aria-hidden="true">404</p>
        <h1 className={styles.title} id="not-found-title">Page not found</h1>
        <p className={styles.description}>This page or record may have been moved or deleted.</p>
        <Link className={styles.action} href="/profiles">Back to profiles</Link>
      </div>
    </section>
  );
}
