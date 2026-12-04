"use server";

import bcrypt from "bcryptjs";
import mysql from "mysql2/promise";
import { SignupFormSchema, FormState } from "@/app/lib/definitions";
import { getSession } from "@/app/lib/session";
import type { ResultSetHeader, RowDataPacket } from "mysql2";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

type UserCredential = RowDataPacket & {
  user_id: number;
  username: string;
  email: string;
  password: string;
};

type LoginActionState = { error: "invalid" } | undefined;

const pool = mysql.createPool({
  host: process.env.DB_HOST,
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  port: Number(process.env.DB_PORT ?? 3306),
  ssl: process.env.DB_SSL === "true" ? { minVersion: "TLSv1.2" } : undefined,
});

export async function signup(
  state: FormState,
  formData: FormData
): Promise<FormState> {
  const validatedFields = SignupFormSchema.safeParse({
    name: formData.get("username"),
    email: formData.get("email"),
    password: formData.get("password"),
  });

  if (!validatedFields.success) {
    return {
      errors: validatedFields.error.flatten().fieldErrors,
    };
  }

  const { name, email, password } = validatedFields.data;
  const hashedPassword = await bcrypt.hash(password, 10);

  try 
  {
    const [result] = await pool.execute<ResultSetHeader>(
    `INSERT INTO users (username, email, password, date_of_birth)
    VALUES (?, ?, ?, '2000-01-01')`,
    [name, email, hashedPassword]
    );

    const session = await getSession();

    session.id = result.insertId;
    session.username = name;
    session.email = email;
    session.isLoggedIn = true;

    await session.save();
  } 
  catch (error) 
  {
    console.error("Signup failed:", error);

    return {
      message: "An error occurred while creating your account.",
    };
  }

    redirect("/");
}

export async function login(
  _previousState: LoginActionState,
  formData: FormData
): Promise<LoginActionState> {
  const username = formData.get("username");
  const password = formData.get("password");

  if (
    typeof username !== "string" ||
    !username ||
    typeof password !== "string" ||
    !password
  ) {
    return { error: "invalid" };
  }

  const [users] = await pool.execute<UserCredential[]>(
    "SELECT user_id, username, email, password FROM users WHERE username = ?",
    [username]
  );
  const [user] = users;

  if (!user || !(await bcrypt.compare(password, user.password))) {
    return { error: "invalid" };
  }

  const session = await getSession();
  session.id = user.user_id;
  session.username = user.username;
  session.email = user.email;
  session.isLoggedIn = true;
  await session.save();
  revalidatePath("/");
  redirect("/");
}
