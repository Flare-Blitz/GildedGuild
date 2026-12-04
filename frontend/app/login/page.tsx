import {
  AuthDivider,
  AuthFooter,
  AuthFooterGroup,
  AuthFooterLink,
  AuthForm,
  AuthShell,
  AuthSubmitButton,
} from "../ui/auth-ui";
import LoginForm from "../ui/login-form";
import { guestLogin } from "../actions/login";

export default async function Login({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const { error } = await searchParams;

  return (
    <AuthShell
      headingId="login-heading"
      eyebrow="Member access"
      title="Enter the Guild"
      description="Sign in to continue your adventure."
    >
      <LoginForm initialInvalid={error === "invalid"} />

      <AuthFooterGroup>
        <AuthFooter>
          New to the guild?{" "}
          <AuthFooterLink href="/register">Create an account</AuthFooterLink>
        </AuthFooter>
        <AuthDivider />
        <AuthForm action={guestLogin}>
          <AuthSubmitButton appearance="secondary" id="guest-login">
            Continue as guest
          </AuthSubmitButton>
        </AuthForm>
      </AuthFooterGroup>
    </AuthShell>
  );
}
