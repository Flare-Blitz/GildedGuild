"use client";

import { login } from "@/app/actions/auth";
import {
  AuthField,
  AuthForm,
  AuthNotice,
  AuthSubmitButton,
} from "@/app/ui/auth-ui";
import { useActionState, useState } from "react";
import type { ChangeEvent } from "react";

type LoginValues = {
  username: string;
  password: string;
};

export default function LoginForm({
  initialInvalid = false,
}: {
  initialInvalid?: boolean;
}) {
  const [state, action, pending] = useActionState(login, undefined);
  const [values, setValues] = useState<LoginValues>({
    username: "",
    password: "",
  });

  const handleChange =
    (field: keyof LoginValues) => (event: ChangeEvent<HTMLInputElement>) => {
      const value = event.currentTarget.value;
      setValues((current) => ({ ...current, [field]: value }));
    };

  return (
    <>
      {(initialInvalid || state?.error === "invalid") && (
        <AuthNotice>Invalid username or password.</AuthNotice>
      )}

      <AuthForm action={action}>
        <AuthField
          id="username"
          name="username"
          label="Username"
          autoComplete="username"
          placeholder="Enter your username"
          value={values.username}
          onChange={handleChange("username")}
        />
        <AuthField
          id="password"
          name="password"
          label="Password"
          type="password"
          autoComplete="current-password"
          placeholder="Enter your password"
          value={values.password}
          onChange={handleChange("password")}
        />
        <AuthSubmitButton disabled={pending}>Sign in</AuthSubmitButton>
      </AuthForm>
    </>
  );
}
