import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Google_Sans } from "next/font/google";
import "./globals.css";

export const metadata: Metadata = {
	title: "chrysalis",
	description: "Browser profile manager",
	icons: { icon: { url: "/favicon.svg", type: "image/svg+xml" } },
};

const googleSans = Google_Sans({
	subsets: ["latin", "cyrillic"],
	weight: ["400", "500", "700"],
	display: "swap",
	variable: "--font-google-sans",
});

/** Provides the document layout for every page. */
export default function RootLayout({ children }: { children: ReactNode }) {
	return (
		<html lang="en" data-theme="light" className={googleSans.variable}>
			<body className={`${googleSans.className} bg-white`}>
				<div className="mx-auto w-full max-w-7xl">{children}</div>
			</body>
		</html>
	);
}
