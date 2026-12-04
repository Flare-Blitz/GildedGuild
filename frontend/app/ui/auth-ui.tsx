"use client";

import Image from "next/image";
import {
  Badge,
  Box,
  Button,
  Field,
  Flex,
  Heading,
  Input,
  Link,
  Text,
} from "@chakra-ui/react";
import type {
  ChangeEventHandler,
  ComponentPropsWithoutRef,
  ReactNode,
} from "react";
import guildLogo from "../images/GildedGuildLogo.png";
import styles from "./auth-ui.module.css";

type AuthShellProps = {
  headingId: string;
  eyebrow: string;
  title: string;
  description: string;
  children: ReactNode;
};

export function AuthShell({
  headingId,
  eyebrow,
  title,
  description,
  children,
}: AuthShellProps) {
  return (
    <Box as="main" className={styles.page}>
      <Flex className={styles.frame}>
        <Box as="section" className={styles.brand} aria-label="Gilded Guild">
          <Box className={styles.logoPlate}>
            <Image
              src={guildLogo}
              alt="Gilded Guild"
              priority
              className={styles.logoImage}
            />
          </Box>

          <Badge className={styles.gameTag}>
            Play a game against reinforcement learning bots
          </Badge>

          <Box className={styles.brandCopy}>
            <Heading as="h1" className={styles.brandHeading}>
              A kingdom of strategy awaits.
            </Heading>
            <Text as="p" className={styles.brandDescription}>
              Gather your courage, enter the guild, and test your tactics against
              intelligent opponents.
            </Text>
          </Box>
        </Box>

        <Box
          as="section"
          aria-labelledby={headingId}
          className={styles.panel}
        >
          <Box className={styles.panelContent}>
            <Box className={styles.panelHeading}>
              <Text as="p" className={styles.eyebrow}>
                {eyebrow}
              </Text>
              <Heading id={headingId} as="h2" className={styles.panelTitle}>
                {title}
              </Heading>
              <Text as="p" className={styles.panelDescription}>
                {description}
              </Text>
            </Box>
            {children}
          </Box>
        </Box>
      </Flex>
    </Box>
  );
}

type AuthFieldProps = {
  id: string;
  name: string;
  label: string;
  placeholder: string;
  type?: "text" | "email" | "password";
  autoComplete?: string;
  value?: string;
  onChange?: ChangeEventHandler<HTMLInputElement>;
  error?: ReactNode;
  required?: boolean;
};

export function AuthField({
  id,
  name,
  label,
  placeholder,
  type = "text",
  autoComplete,
  value,
  onChange,
  error,
  required = true,
}: AuthFieldProps) {
  return (
    <Field.Root
      className={styles.field}
      required={required}
      invalid={Boolean(error)}
    >
      <Field.Label htmlFor={id} className={styles.fieldLabel}>
        {label}
        {required && (
          <Field.RequiredIndicator className={styles.requiredIndicator} />
        )}
      </Field.Label>
      <Input
        id={id}
        name={name}
        type={type}
        autoComplete={autoComplete}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        className={styles.input}
        aria-invalid={Boolean(error) || undefined}
      />
      {error && (
        <Field.ErrorText className={styles.fieldError}>
          {error}
        </Field.ErrorText>
      )}
    </Field.Root>
  );
}

export function AuthForm(props: ComponentPropsWithoutRef<"form">) {
  return <form {...props} className={styles.form} />;
}

type AuthSubmitButtonProps = {
  children: ReactNode;
  id?: string;
  disabled?: boolean;
  appearance?: "primary" | "secondary";
};

export function AuthSubmitButton({
  children,
  id,
  disabled,
  appearance = "primary",
}: AuthSubmitButtonProps) {
  return (
    <Button
      id={id}
      type="submit"
      disabled={disabled}
      className={
        appearance === "primary" ? styles.primaryButton : styles.secondaryButton
      }
    >
      {children}
    </Button>
  );
}

export function AuthNotice({ children }: { children: ReactNode }) {
  return (
    <Text role="alert" className={styles.notice}>
      {children}
    </Text>
  );
}

export function AuthFooter({ children }: { children: ReactNode }) {
  return <Text className={styles.footerText}>{children}</Text>;
}

export function AuthFooterLink({
  href,
  children,
}: {
  href: string;
  children: ReactNode;
}) {
  return (
    <Link href={href} className={styles.footerLink}>
      {children}
    </Link>
  );
}

export function AuthDivider() {
  return <Box className={styles.divider} aria-hidden="true" />;
}

export function AuthFooterGroup({ children }: { children: ReactNode }) {
  return <Box className={styles.footerGroup}>{children}</Box>;
}
