import { logout } from "@/app/actions/login";
import { redirect } from "next/navigation";
import Image from "next/image";
import { Badge, Box, Button, Heading, Link, Text } from "@chakra-ui/react";
import { getSession } from "./lib/session";
import guildLogo from "./images/GildedGuildLogo.png";
import styles from "./dashboard.module.css";


export default async function Home() {
  const session = await getSession();

  if (!session.isLoggedIn) {
    redirect('/login');
  }

  const username = session.username || "Adventurer";
  const avatar = username.trim().charAt(0).toUpperCase() || "G";

  return (
    <Box className={styles.page}>
      <Box as="header" className={styles.header}>
        <Box className={styles.logoPlate}>
          <Image
            src={guildLogo}
            alt="Gilded Guild"
            priority
            className={styles.logo}
          />
        </Box>

        <Box className={styles.account}>
          <Box className={styles.avatar} aria-hidden="true">
            {avatar}
          </Box>
          <Text className={styles.username}>{username}</Text>
          <form action={logout} className={styles.logoutForm}>
            <Button type="submit" className={styles.logoutButton}>
              Log out
            </Button>
          </form>
        </Box>
      </Box>

      <Box as="main" className={styles.main}>
        <Box className={styles.dashboardGrid}>
          <Box className={styles.welcome}>
            <Text className={styles.eyebrow}>Your guild hall</Text>
            <Heading id="title-card" as="h1" className={styles.welcomeTitle}>
              Welcome, {username}.
            </Heading>
          </Box>

          <Box
            as="section"
            className={styles.gameCard}
            aria-labelledby="dashboard-game-title"
          >
            <Heading id="dashboard-game-title" as="h2" className={styles.gameTitle}>
              Play Gilded Guild
            </Heading>
            <Text className={styles.gameDescription}>
              Play the game in Unity.
            </Text>
            <Link id="go-to-game" href="/game" className={styles.gameLink}>
              Play
            </Link>
          </Box>
        </Box>
      </Box>
    </Box>
  );
}