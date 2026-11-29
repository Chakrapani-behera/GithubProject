def login(username, password):

    user = find_user(username)

    result = authenticate(
        user,
        password
    )

    save_session(user)

    return result


def logout(username):

    delete_session(username)