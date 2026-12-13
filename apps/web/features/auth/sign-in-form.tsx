"use client";

import { ArrowRight, Eye, EyeSlash, Lock, Person } from "@gravity-ui/icons";
import {
  Alert,
  Button,
  Card,
  InputGroup,
  Label,
  Spinner,
  TextField,
} from "@heroui/react";
import { linkVariants } from "@heroui/styles";
import Link from "next/link";
import { useActionState, useState } from "react";
import { signIn } from "./sign-in";

/** Renders credentials and feedback for the sign-in flow. */
export function SignInForm() {
  const [state, action, pending] = useActionState(signIn, { status: "idle" });
  const [passwordVisible, setPasswordVisible] = useState(false);
  const complete = state.status === "success";

  return (
    <Card variant="transparent" className="w-full gap-8 p-0">
      <Card.Header className="gap-2 p-0">
        <h1 className="text-3xl font-semibold sm:text-4xl">Sign In</h1>
        <p className="text-sm leading-6 text-muted">
          Log in to manage your browser profiles.
        </p>
      </Card.Header>
      <Card.Content className="p-0">
        {complete ? (
          <div className="grid gap-5">
            <Alert role="status" status="success">
              <Alert.Indicator />
              <Alert.Content>
                <Alert.Title>You’re signed in</Alert.Title>
              </Alert.Content>
            </Alert>
            <Link href="/" className={linkVariants().base()}>
              Back to home
            </Link>
          </div>
        ) : (
          <form action={action} aria-busy={pending} className="grid gap-5">
            <TextField name="username" isRequired className="w-full">
              <Label>Username</Label>
              <InputGroup className="min-h-12 rounded-xl">
                <InputGroup.Prefix>
                  <Person aria-hidden="true" className="size-4 text-muted" />
                </InputGroup.Prefix>
                <InputGroup.Input
                  autoComplete="username"
                  style={{ paddingInlineStart: 12 }}
                  maxLength={128}
                />
              </InputGroup>
            </TextField>
            <TextField
              name="password"
              type={passwordVisible ? "text" : "password"}
              isRequired
              className="w-full"
            >
              <Label>Password</Label>
              <InputGroup className="min-h-12 rounded-xl">
                <InputGroup.Prefix>
                  <Lock aria-hidden="true" className="size-4 text-muted" />
                </InputGroup.Prefix>
                <InputGroup.Input
                  autoComplete="current-password"
                  style={{ paddingInline: 12 }}
                  maxLength={1024}
                />
                <InputGroup.Suffix>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    isIconOnly
                    aria-label={
                      passwordVisible ? "Hide password" : "Show password"
                    }
                    onPress={() => setPasswordVisible((visible) => !visible)}
                  >
                    {passwordVisible ? (
                      <EyeSlash aria-hidden="true" />
                    ) : (
                      <Eye aria-hidden="true" />
                    )}
                  </Button>
                </InputGroup.Suffix>
              </InputGroup>
            </TextField>
            {state.status === "error" && (
              <Alert
                role="alert"
                status="danger"
                className="-my-2"
                style={{ padding: "4px 8px", gap: 6 }}
              >
                <Alert.Indicator style={{ padding: "2px 0 0" }} />
                <Alert.Content>
                  <Alert.Description className="leading-5">{state.message}</Alert.Description>
                </Alert.Content>
              </Alert>
            )}
            <Button
              className="mt-1 min-h-12 w-full rounded-xl font-semibold"
              type="submit"
              isPending={pending}
            >
              {pending && (
                <Spinner size="sm" aria-hidden="true" color="current" />
              )}
              {pending ? "Logging in..." : "Log In"}
              {!pending && <ArrowRight aria-hidden="true" className="size-4" />}
            </Button>
          </form>
        )}
      </Card.Content>
    </Card>
  );
}
