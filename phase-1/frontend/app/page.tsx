"use client";
const API_URL = process.env.NEXT_PUBLIC_API_URL;
export default function Home() {
  const connectGitHub=async()=>{
    window.location.href=`${API_URL}/api/github/login`;
  }
  return (
    <main>
      <h1>AI Code Analyzer</h1>
      <button onClick={connectGitHub}>
        Connect GitHub
      </button>
    </main>
  );
}
