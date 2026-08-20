"""
Entry point for Agent in a Box.
"""

from .agent import AgentInABox


def main():
    agent = AgentInABox()
    agent.start()


if __name__ == "__main__":
    main()
