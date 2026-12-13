import { NextResponse } from "next/server";
import { compile } from "tailwindcss";
import {
	standaloneStatusBody,
	statusPageClasses as styles,
} from "../ui/status-page-style";
import { unavailableMessage, unavailableTitle } from "./failure";

let statusCss: Promise<string> | undefined;

/** Compiles the shared utility classes once for responses outside the app layout. */
function standaloneCss() {
	statusCss ??= compile("@tailwind utilities;").then((compiler) =>
		compiler.build(
			[...Object.values(styles), standaloneStatusBody].flatMap((classes) =>
				classes.split(" "),
			),
		),
	);
	return statusCss;
}

/** Returns a standalone 503 document that works before the app can render. */
export async function unavailablePage(headOnly: boolean) {
	return new NextResponse(
		headOnly
			? null
			: `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <title>503 — ${unavailableTitle} | chrysalis</title>
  <style>${await standaloneCss()}</style>
</head>
<body class="${standaloneStatusBody}">
  <main class="${styles.container}" aria-labelledby="unavailable-title">
    <div class="${styles.content}">
      <p class="${styles.code}" aria-hidden="true">503</p>
      <h1 class="${styles.title}" id="unavailable-title">${unavailableTitle}</h1>
      <p class="${styles.description}">${unavailableMessage}</p>
      <a class="${styles.action}" href="">Try again</a>
    </div>
  </main>
</body>
</html>`,
		{
			status: 503,
			headers: {
				"Content-Type": "text/html; charset=utf-8",
				"Cache-Control": "no-store",
			},
		},
	);
}
