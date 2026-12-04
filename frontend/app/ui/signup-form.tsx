'use client'

import { signup } from '@/app/actions/auth'
import {
  AuthField,
  AuthForm,
  AuthNotice,
  AuthSubmitButton,
} from '@/app/ui/auth-ui'
import { useActionState, useState } from 'react'
import type { ChangeEvent } from 'react'

type SignupValues = {
  username: string
  email: string
  password: string
}

export default function SignupForm() {
  const [state, action, pending] = useActionState(signup, undefined)
  const [values, setValues] = useState<SignupValues>({
    username: '',
    email: '',
    password: '',
  })

  const handleChange =
    (field: keyof SignupValues) => (event: ChangeEvent<HTMLInputElement>) => {
      const value = event.currentTarget.value
      setValues((current) => ({ ...current, [field]: value }))
    }

  return (
    <AuthForm action={action}>
      <AuthField
        id="username"
        name="username"
        label="Username"
        autoComplete="username"
        placeholder="Choose a username"
        value={values.username}
        onChange={handleChange('username')}
        error={state?.errors?.name?.[0]}
      />
      <AuthField
        id="email"
        name="email"
        label="Email"
        type="email"
        autoComplete="email"
        placeholder="Enter your email"
        value={values.email}
        onChange={handleChange('email')}
        error={state?.errors?.email?.[0]}
      />
      <AuthField
        id="password"
        name="password"
        label="Password"
        type="password"
        autoComplete="new-password"
        placeholder="Create a password"
        value={values.password}
        onChange={handleChange('password')}
        error={
          state?.errors?.password && (
            <ul>
              {state.errors.password.map((error) => (
                <li key={error}>{error}</li>
              ))}
            </ul>
          )
        }
      />
      {state?.message && <AuthNotice>{state.message}</AuthNotice>}
      <AuthSubmitButton disabled={pending}>Create account</AuthSubmitButton>
    </AuthForm>
  )
}