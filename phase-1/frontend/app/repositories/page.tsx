"use client";

import { useEffect, useState } from "react";

type Repository = {
  id: number;
  name: string;
  full_name: string;
  private: boolean;
  html_url: string;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL;

export default function RepositoriesPage() {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const analyzeRepository = async (repo: Repository) => {
  try {
    const response = await fetch(
      `${API_URL}/api/github/repositories/clone`,
      {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          full_name: repo.full_name,
        }),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Failed to clone repository");
    }

    console.log(data);

    alert("Repository added successfully!");

  } catch (error) {
    console.error(error);
    alert("Failed to add repository");
  }
};
  useEffect(() => {
    const fetchRepositories = async () => {
      try {
        const response = await fetch(
          `${API_URL}/api/github/repositories`,
          {
            credentials: "include",
          }
        );

        if (!response.ok) {
          throw new Error("Failed to fetch repositories");
        }

        const data: Repository[] = await response.json();

        setRepositories(data);
      } catch (error) {
        console.error(error);
        setError("Unable to load repositories");
      } finally {
        setLoading(false);
      }
    };

    fetchRepositories();
  }, []);

  if (loading) {
    return <p>Loading repositories...</p>;
  }

  if (error) {
    return <p>{error}</p>;
  }

  return (
    <main>
      <h1>Your GitHub Repositories</h1>

      {repositories.length === 0 ? (
        <p>No repositories found.</p>
      ) : (
        <div>
          {repositories.map((repo) => (
            <div key={repo.id}>
              <h2>{repo.name}</h2>

              <p>{repo.full_name}</p>

              <p>
                {repo.private ? "Private" : "Public"}
              </p>

              <button
                onClick={() => analyzeRepository(repo)}
              >
                Analyze Repository
              </button>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}