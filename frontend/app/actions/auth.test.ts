import bcrypt from "bcryptjs";
import { expect } from "@jest/globals";
import { login, signup } from "@/app/actions/auth";
import { getSession } from "@/app/lib/session";
import { redirect } from "next/navigation";

const mockSave = jest.fn();
const mockSession = {
  id: 0,
  username: "",
  email: "",
  isLoggedIn: false,
  save: mockSave,
};

jest.mock("mysql2/promise", () => {
  const execute = jest.fn();
  return {
    __esModule: true,
    __mockExecute: execute,
    default: {
      createPool: () => ({ execute }),
    },
  };
});

jest.mock("@/app/lib/session", () => ({
  getSession: jest.fn(),
}));

jest.mock("next/cache", () => ({
  revalidatePath: jest.fn(),
}));

jest.mock("next/navigation", () => ({
  redirect: jest.fn(() => {
    throw new Error("NEXT_REDIRECT");
  }),
}));

const mockExecute = jest.requireMock("mysql2/promise").__mockExecute as jest.Mock;

const createFormData = (values: Record<string, string>) => {
  const formData = new FormData();
  for (const [key, value] of Object.entries(values)) {
    formData.set(key, value);
  }
  return formData;
};

describe("authentication actions", () => {
  beforeEach(() => {
    mockExecute.mockReset();
    mockSave.mockReset();
    (getSession as jest.Mock).mockResolvedValue(mockSession);
    mockSave.mockResolvedValue(undefined);
  });

  it("hashes the password before saving a new account", async () => {
    const password = "GuildPass1!";
    mockExecute.mockResolvedValueOnce([{ insertId: 42 }, []]);

    await expect(
      signup(
        undefined,
        createFormData({
          username: "guildmember",
          email: "member@example.com",
          password,
        })
      )
    ).rejects.toThrow("NEXT_REDIRECT");

    const savedPassword = mockExecute.mock.calls[0][1][2] as string;
    expect(savedPassword).not.toBe(password);
    expect(savedPassword).toMatch(/^\$2[aby]\$/);
    await expect(bcrypt.compare(password, savedPassword)).resolves.toBe(true);
    expect(mockSession).toMatchObject({
      id: 42,
      username: "guildmember",
      email: "member@example.com",
      isLoggedIn: true,
    });
    expect(mockSave).toHaveBeenCalledTimes(1);
    expect(redirect).toHaveBeenCalledWith("/");
  });

  it("rejects registration with a password that fails validation", async () => {
    const result = await signup(
      undefined,
      createFormData({
        username: "guildmember",
        email: "member@example.com",
        password: "short",
      })
    );

    expect(result?.errors?.password).toBeDefined();
    expect(mockExecute).not.toHaveBeenCalled();
    expect(mockSave).not.toHaveBeenCalled();
  });

  it("logs in when the password matches the stored hash", async () => {
    const password = "GuildPass1!";
    const passwordHash = await bcrypt.hash(password, 10);
    mockExecute.mockResolvedValueOnce(
      [
        [
          {
            user_id: 42,
            username: "guildmember",
            email: "member@example.com",
            password: passwordHash,
          },
        ],
        [],
      ]
    );

    await expect(
      login(
        undefined,
        createFormData({ username: "guildmember", password })
      )
    ).rejects.toThrow("NEXT_REDIRECT");

    expect(mockSession).toMatchObject({
      id: 42,
      username: "guildmember",
      email: "member@example.com",
      isLoggedIn: true,
    });
    expect(mockSave).toHaveBeenCalledTimes(1);
    expect(redirect).toHaveBeenCalledWith("/");
  });

  it("rejects a login when the password does not match the stored hash", async () => {
    const passwordHash = await bcrypt.hash("AnotherPass1!", 10);
    mockExecute.mockResolvedValueOnce(
      [
        [
          {
            user_id: 42,
            username: "guildmember",
            email: "member@example.com",
            password: passwordHash,
          },
        ],
        [],
      ]
    );

    await expect(
      login(
        undefined,
        createFormData({
          username: "guildmember",
          password: "GuildPass1!",
        })
      )
    ).resolves.toEqual({ error: "invalid" });

    expect(mockSave).not.toHaveBeenCalled();
    expect(redirect).not.toHaveBeenCalled();
  });
});
