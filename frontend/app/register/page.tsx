import {
  AuthDivider,
  AuthFooter,
  AuthFooterGroup,
  AuthFooterLink,
  AuthShell,
} from "@/app/ui/auth-ui";
import SignupForm from "@/app/ui/signup-form";

export default function Register() {
  return (
    <AuthShell
      headingId="register-heading"
      eyebrow="Create your account"
      title="Join the Guild"
      description="Create an account to save your place and continue your adventure."
    >
      <SignupForm />
      <AuthFooterGroup>
        <AuthDivider />
        <AuthFooter>
          Already a member? <AuthFooterLink href="/login">Sign in</AuthFooterLink>
        </AuthFooter>
      </AuthFooterGroup>
    </AuthShell>
  );
}